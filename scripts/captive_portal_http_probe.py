#!/usr/bin/env python3
"""Record the first HTTP response received by a lab HotSpot client.

Run this only from a disposable device connected to the authorised lab SSID.
The probe sends one ordinary HTTP GET and deliberately does not follow a
redirect. This makes a captive-portal redirect visible without submitting
credentials, changing RouterOS, or attempting to bypass authentication.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEFAULT_URL = "http://neverssl.com/"
USER_AGENT = "HotSpot-Lab-Captive-Portal-Probe/1.0"
RESPONSE_HEADERS = ("location", "content-type", "content-length", "server", "set-cookie")


class NoRedirect(HTTPRedirectHandler):
    """Return the portal's first redirect instead of automatically following it."""

    def redirect_request(self, request, fp, code, message, headers, new_url):  # type: ignore[override]
        """Return None, which tells urllib not to follow the redirect."""
        return None


def parse_args() -> argparse.Namespace:
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help=f"HTTP URL to request once (default: {DEFAULT_URL})",
    )
    parser.add_argument("--timeout", type=float, default=10, help="Request timeout in seconds")
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional local JSON output path; use a Git-ignored snapshots/ path",
    )
    return parser.parse_args()


def selected_headers(headers: Any) -> dict[str, str]:
    """Keep only the headers listed in RESPONSE_HEADERS; the rest is noise here."""
    return {
        name: value
        for name in RESPONSE_HEADERS
        if (value := headers.get(name)) is not None
    }


def response_payload(response: Any, elapsed_ms: int) -> dict[str, Any]:
    """Build the JSON report for one HTTP answer (a redirect counts as an answer)."""
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "request": {
            "method": "GET",
            "url": response.url,
            "follow_redirects": False,
            "user_agent": USER_AGENT,
        },
        "response": {
            "status": response.status,
            "reason": response.reason,
            "headers": selected_headers(response.headers),
            "elapsed_ms": elapsed_ms,
        },
    }


def main() -> int:
    """Send one GET, print the report and optionally save it.

    Exit codes: 0 report written (also when the network failed; see `error` in
    the report), 2 bad option.
    """
    args = parse_args()
    if args.timeout <= 0:
        print("--timeout must be greater than zero.", file=sys.stderr)
        return 2
    if not args.url.startswith("http://"):
        print("Use an explicit http:// URL to observe the captive-portal redirect.", file=sys.stderr)
        return 2

    request = Request(args.url, headers={"User-Agent": USER_AGENT})
    opener = build_opener(NoRedirect())
    started = time.monotonic()
    try:
        with opener.open(request, timeout=args.timeout) as response:
            result = response_payload(response, round((time.monotonic() - started) * 1000))
    except HTTPError as response:
        result = response_payload(response, round((time.monotonic() - started) * 1000))
    except URLError as exc:
        result = {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "request": {
                "method": "GET",
                "url": args.url,
                "follow_redirects": False,
                "user_agent": USER_AGENT,
            },
            "error": str(exc.reason),
            "elapsed_ms": round((time.monotonic() - started) * 1000),
        }

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
