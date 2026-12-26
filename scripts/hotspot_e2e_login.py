#!/usr/bin/env python3
"""Run the authorised HotSpot login protocol from a real lab client.

Without --execute, only the RouterOS handoff form is inspected. With
--execute, an interactive test-account login is verified by the portal API, converted
to the RouterOS CHAP response, and submitted to the current HotSpot session.
Reports contain statuses and field names only--never credentials or handoff
values.
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEFAULT_ROUTER_LOGIN = "http://10.42.0.1/login"
DEFAULT_DESTINATION = "http://neverssl.com/"
USER_AGENT = "HotSpot-Lab-E2E-Login/1.0"
SENSITIVE_FIELDS = {"mac", "ip", "linklogin", "linkorig", "linkstatus", "chapid", "chapchallenge", "linkloginonly"}


class NoRedirect(HTTPRedirectHandler):
    """Block automatic redirects so the router's own answer stays visible."""

    def redirect_request(self, request, fp, code, message, headers, new_url):  # type: ignore[override]
        """Return None, which tells urllib not to follow the redirect."""
        return None


class HandoffParser(HTMLParser):
    """Collect the action, method and hidden fields of the form named `redirect`."""

    def __init__(self) -> None:
        """Start with no form found."""
        super().__init__()
        self.action = ""
        self.method = ""
        self.fields: dict[str, str] = {}
        self.in_redirect_form = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Remember the first `redirect` form and every named input inside it."""
        values = {key: value or "" for key, value in attrs}
        if tag == "form" and values.get("name") == "redirect" and not self.action:
            self.action = values.get("action", "")
            self.method = values.get("method", "get").lower()
            self.in_redirect_form = True
        elif tag == "input" and self.in_redirect_form and values.get("name"):
            self.fields[values["name"]] = values.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        """Stop collecting inputs when the form closes."""
        if tag == "form" and self.in_redirect_form:
            self.in_redirect_form = False


def args() -> argparse.Namespace:
    """Read the command-line options. The password is not one of them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-base", required=True, help="portal API base, e.g. http://<host>/api/v1")
    parser.add_argument("--login-path", default="/hotspot/login/", help="Login endpoint under the API base.")
    parser.add_argument("--portal-path", default="/guest-login/", help="Portal path that is followed by the branch code.")
    parser.add_argument("--router-login", default=DEFAULT_ROUTER_LOGIN)
    parser.add_argument("--destination", default=DEFAULT_DESTINATION)
    parser.add_argument("--username", help="Test username; omit to be prompted in --execute mode.")
    parser.add_argument("--execute", action="store_true", help="Perform the authenticated test login.")
    parser.add_argument("--terms-accepted", action="store_true")
    parser.add_argument("--data-sharing-consent", action="store_true")
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--report", type=Path, default=Path("reports/e2e-login-latest.json"))
    return parser.parse_args()


def http(url: str, timeout: float, data: bytes | None = None, content_type: str | None = None) -> tuple[int, dict[str, str], bytes]:
    """Send one request and return (status, headers, body), also for HTTP errors.

    POST when `data` is given, otherwise GET.
    """
    headers = {"User-Agent": USER_AGENT}
    if content_type:
        headers["Content-Type"] = content_type
    request = Request(url, data=data, headers=headers)
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            return response.status, dict(response.headers.items()), response.read()
    except HTTPError as response:
        return response.code, dict(response.headers.items()), response.read()


def load_handoff(router_login: str, destination: str, timeout: float) -> HandoffParser:
    """Fetch the router login page and return its parsed handoff form.

    Stops with RuntimeError if a field needed for the CHAP login is missing.
    """
    separator = "&" if "?" in router_login else "?"
    status, _, body = http(f"{router_login}{separator}dst={quote(destination, safe='')}", timeout)
    if status != 200:
        raise RuntimeError(f"RouterOS login page returned HTTP {status}.")
    parser = HandoffParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    required = {"linkloginonly", "linkstatus", "chapid", "chapchallenge"}
    if not parser.action or required.difference(parser.fields):
        raise RuntimeError("RouterOS handoff form is incomplete; login was not attempted.")
    return parser


def branch_code(action: str, portal_path: str) -> str:
    """Take the site code out of the form address: /guest-login/<SITE_CODE>."""
    found = re.search(re.escape(portal_path) + r"([^/?#]+)", urlsplit(action).path)
    if not found:
        raise RuntimeError("branch code is missing from the handoff action.")
    return found.group(1)


def router_bytes(value: str) -> bytes:
    """Match the frontend's octal escape parsing and byte-level MD5 inputs."""
    output = bytearray()
    index = 0
    while index < len(value):
        if value[index] == "\\" and index + 1 < len(value) and value[index + 1] in "01234567":
            end = index + 1
            while end < len(value) and end < index + 4 and value[end] in "01234567":
                end += 1
            output.append(int(value[index + 1:end], 8))
            index = end
            continue
        char = ord(value[index])
        if char > 255:
            raise RuntimeError("CHAP input contains a non-byte character.")
        output.append(char)
        index += 1
    return bytes(output)


def chap_hash(chap_id: str, password: str, challenge: str) -> str:
    """CHAP response: MD5 over id + password + challenge, joined as raw bytes."""
    return hashlib.md5(router_bytes(chap_id) + router_bytes(password) + router_bytes(challenge)).hexdigest()


def run() -> int:
    """Run the test in order and write a report without secrets.

    1. Read the handoff form from the router.
    2. Only with --execute: log in at the portal API with the test account.
    3. Compute the CHAP response and send it to the router.
    4. Request a normal HTTP page; it should no longer redirect to /login.

    The report records what happened in steps 3 and 4; it does not judge them, so
    read `still_redirects_to_login`. Exit codes: 0 report written, 1 a step
    failed, 2 bad option.
    """
    options = args()
    if options.timeout <= 0 or not options.api_base.startswith(("http://", "https://")):
        print("Use a positive timeout and an explicit http:// or https:// API base.", file=sys.stderr)
        return 2
    report: dict[str, object] = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "stage": "e2e_login",
        "executed": options.execute,
        "sensitive_values_recorded": False,
    }
    try:
        started = time.monotonic()
        handoff = load_handoff(options.router_login, options.destination, options.timeout)
        action = urlsplit(handoff.action)
        report["handoff"] = {
            "form_found": True,
            "method": handoff.method,
            "targets_portal": action.path.startswith(options.portal_path),
            "target_port": action.port,
            "context_fields_present": sorted(SENSITIVE_FIELDS.intersection(handoff.fields)),
            "chap_context_present": {"chapid", "chapchallenge"}.issubset(handoff.fields),
            "elapsed_ms": round((time.monotonic() - started) * 1000),
        }
        discovered_branch = branch_code(handoff.action, options.portal_path)
        report["branch_code_found"] = bool(discovered_branch)

        if options.execute:
            test_username = options.username or input("Test username: ")
            test_password = getpass.getpass("Test password: ")
            if not test_username or not test_password:
                raise RuntimeError("A test username and password are required for --execute.")
            payload = json.dumps({
                "login_type": "USERNAME_PASSWORD", "branch_code": discovered_branch,
                "username": test_username, "password": test_password,
                "terms_accepted": options.terms_accepted,
                "data_sharing_consent": options.data_sharing_consent,
            }).encode("utf-8")
            api_status, _, api_body = http(
                f"{options.api_base.rstrip('/')}{options.login_path}", options.timeout,
                payload, "application/json",
            )
            response = json.loads(api_body.decode("utf-8")) if api_status == 200 else {}
            accepted = bool(response.get("success") and response.get("username") and response.get("password"))
            report["portal_api"] = {"status": api_status, "accepted": accepted}
            if not accepted:
                raise RuntimeError(f"portal API did not accept the test login (HTTP {api_status}).")

            fields = handoff.fields
            password_hash = chap_hash(fields["chapid"], response["password"], fields["chapchallenge"])
            query = urlencode({"username": response["username"], "password": password_hash, "dst": fields["linkstatus"], "popup": "true"})
            separator = "&" if "?" in fields["linkloginonly"] else "?"
            router_status, router_headers, _ = http(f"{fields['linkloginonly']}{separator}{query}", options.timeout)
            post_status, post_headers, _ = http(options.destination, options.timeout)
            report["routeros_login"] = {"status": router_status, "redirects_to_login": urlsplit(router_headers.get("Location", "")).path == "/login"}
            report["post_auth_http"] = {"status": post_status, "still_redirects_to_login": urlsplit(post_headers.get("Location", "")).path == "/login"}
    except (RuntimeError, URLError, json.JSONDecodeError) as error:
        report["error_type"] = type(error).__name__
        options.report.parent.mkdir(parents=True, exist_ok=True)
        options.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"E2E login test stopped: {error}", file=sys.stderr)
        return 1

    options.report.parent.mkdir(parents=True, exist_ok=True)
    options.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Sanitised E2E login report written to {options.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
