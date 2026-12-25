#!/usr/bin/env python3
"""Inspect the RouterOS login-page handoff without submitting its form.

The HotSpot login page contains a JavaScript-submitted form that hands a lab
client to the external portal. This tool fetches that page once and reports the
form destination and field names. It never sends the form, submits credentials,
or prints the ephemeral CHAP challenge value.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


DEFAULT_ROUTER_LOGIN = "http://10.42.0.1/login"
DEFAULT_DESTINATION = "http://neverssl.com/"
USER_AGENT = "HotSpot-Lab-Portal-Handoff-Inspector/1.0"
SENSITIVE_FIELDS = {"chapchallenge", "chap-challenge", "password"}


class RedirectFormParser(HTMLParser):
    """Collect the first named redirect form and its hidden input names."""

    def __init__(self) -> None:
        super().__init__()
        self.form: dict[str, str] | None = None
        self.fields: dict[str, str] = {}
        self._inside_redirect_form = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        if tag == "form" and attributes.get("name") == "redirect" and self.form is None:
            self.form = {
                "action": attributes.get("action", ""),
                "method": attributes.get("method", "get").lower(),
            }
            self._inside_redirect_form = True
        elif tag == "input" and self._inside_redirect_form:
            name = attributes.get("name")
            if name:
                self.fields[name] = attributes.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "form" and self._inside_redirect_form:
            self._inside_redirect_form = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--router-login", default=DEFAULT_ROUTER_LOGIN)
    parser.add_argument("--destination", default=DEFAULT_DESTINATION)
    parser.add_argument("--timeout", type=float, default=10)
    return parser.parse_args()


def safe_fields(fields: dict[str, str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for name, value in fields.items():
        if name.lower() in SENSITIVE_FIELDS:
            result[name] = {"present": bool(value), "recorded": False}
        else:
            result[name] = value
    return result


def main() -> int:
    args = parse_args()
    if args.timeout <= 0:
        print("--timeout must be greater than zero.", file=sys.stderr)
        return 2
    if not args.router_login.startswith("http://"):
        print("--router-login must be an explicit http:// URL.", file=sys.stderr)
        return 2

    separator = "&" if "?" in args.router_login else "?"
    url = f"{args.router_login}{separator}dst={quote(args.destination, safe='')}"
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=args.timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            status = response.status
    except HTTPError as exc:
        print(json.dumps({"url": url, "status": exc.code, "error": exc.reason}, indent=2))
        return 1
    except URLError as exc:
        print(json.dumps({"url": url, "error": str(exc.reason)}, indent=2))
        return 1

    parser = RedirectFormParser()
    parser.feed(body)
    result = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "router_login_url": url,
        "router_response_status": status,
        "redirect_form": parser.form,
        "fields": safe_fields(parser.fields),
        "submitted": False,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
