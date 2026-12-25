#!/usr/bin/env python3
"""Create a sanitised pre-auth captive-portal report for the lab repository.

The script runs on a client connected to the authorised lab SSID. It sends one
ordinary HTTP request and reads the RouterOS login page. It never submits the
portal handoff form, sends credentials, or records MAC/IP/CHAP values.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEFAULT_DESTINATION = "http://neverssl.com/"
DEFAULT_ROUTER_LOGIN = "http://10.42.0.1/login"
USER_AGENT = "HotSpot-Lab-Pre-Auth-Reporter/1.0"
EXPECTED_CONTEXT_FIELDS = {
    "mac",
    "ip",
    "linklogin",
    "linkorig",
    "linkstatus",
    "chapid",
    "chapchallenge",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):  # type: ignore[override]
        return None


class RedirectFormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.action = ""
        self.method = ""
        self.fields: set[str] = set()
        self._inside_redirect_form = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        if tag == "form" and attributes.get("name") == "redirect" and not self.action:
            self.action = attributes.get("action", "")
            self.method = attributes.get("method", "get").lower()
            self._inside_redirect_form = True
        elif tag == "input" and self._inside_redirect_form and attributes.get("name"):
            self.fields.add(attributes["name"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "form" and self._inside_redirect_form:
            self._inside_redirect_form = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", default=DEFAULT_DESTINATION)
    parser.add_argument("--router-login", default=DEFAULT_ROUTER_LOGIN)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/pre-auth-latest.json"),
        help="Sanitised report path (default: reports/pre-auth-latest.json)",
    )
    return parser.parse_args()


def fetch_http_redirect(destination: str, timeout: float) -> dict[str, object]:
    request = Request(destination, headers={"User-Agent": USER_AGENT})
    started = time.monotonic()
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            status = response.status
            location = response.headers.get("Location", "")
    except HTTPError as response:
        status = response.code
        location = response.headers.get("Location", "")
    except URLError as exc:
        return {"error": type(exc.reason).__name__, "elapsed_ms": round((time.monotonic() - started) * 1000)}

    location_parts = urlsplit(location)
    return {
        "status": status,
        "redirect_is_router_login": location_parts.path == "/login" and bool(location_parts.query),
        "redirect_preserves_destination": "dst=" in location_parts.query,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
    }


def inspect_router_login(router_login: str, destination: str, timeout: float) -> dict[str, object]:
    separator = "&" if "?" in router_login else "?"
    request_url = f"{router_login}{separator}dst={quote(destination, safe='')}"
    request = Request(request_url, headers={"User-Agent": USER_AGENT})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            status = response.status
    except HTTPError as exc:
        return {"status": exc.code, "redirect_form_found": False}
    except URLError as exc:
        return {"error": type(exc.reason).__name__, "redirect_form_found": False}

    parser = RedirectFormParser()
    parser.feed(body)
    action = urlsplit(parser.action)
    return {
        "status": status,
        "redirect_form_found": bool(parser.action),
        "form_method": parser.method,
        "form_targets_portal": action.path.startswith("/guest-login/"),
        "form_target_port": action.port,
        "expected_context_fields_present": sorted(EXPECTED_CONTEXT_FIELDS.intersection(parser.fields)),
        "chap_context_present": {"chapid", "chapchallenge"}.issubset(parser.fields),
        "form_submitted": False,
    }


def main() -> int:
    args = parse_args()
    if args.timeout <= 0:
        print("--timeout must be greater than zero.", file=sys.stderr)
        return 2
    if not args.destination.startswith("http://") or not args.router_login.startswith("http://"):
        print("The pre-auth report requires explicit http:// URLs.", file=sys.stderr)
        return 2

    report = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "stage": "pre_auth",
        "http_probe": fetch_http_redirect(args.destination, args.timeout),
        "router_login": inspect_router_login(args.router_login, args.destination, args.timeout),
        "sensitive_values_recorded": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Sanitised report written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
