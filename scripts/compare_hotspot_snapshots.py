#!/usr/bin/env python3
"""Compare two local HotSpot probe snapshots without exposing client identity.

The input files are outputs from ``mikrotik_hotspot_probe.py``. This script
accepts UTF-8 JSON and the UTF-16 JSON that Windows PowerShell ``Tee-Object``
writes by default. It never contacts RouterOS and never prints an IP address,
MAC address, username, or traffic value. It reports only whether the client
appeared in ``host`` and ``active`` and whether that state matches a normal
login or logout transition.

Examples:
    python scripts/compare_hotspot_snapshots.py \
        --before snapshots/mac-before-login.json \
        --after snapshots/mac-after-login.json \
        --expect login

    python scripts/compare_hotspot_snapshots.py \
        --before snapshots/mac-after-login.json \
        --after snapshots/mac-after-logout.json \
        --expect logout \
        --output snapshots/mac-logout-transition.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


EXPECTED_STATES = {
    "login": ((True, False), (True, True)),
    "logout": ((True, True), (True, False)),
}


def parse_args() -> argparse.Namespace:
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True, help="First local probe JSON file")
    parser.add_argument("--after", type=Path, required=True, help="Second local probe JSON file")
    parser.add_argument(
        "--expect",
        choices=sorted(EXPECTED_STATES),
        required=True,
        help="Expected state change to validate",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional local path for the sanitized report; stdout is always used",
    )
    return parser.parse_args()


def load_snapshot(path: Path) -> dict[str, Any]:
    """Read one probe file and check that it has the two lists we compare.

    Windows PowerShell writes UTF-16 with a byte-order mark, so the encoding is
    chosen from the first bytes. Every problem is raised as ValueError.
    """
    try:
        raw = path.read_bytes()
    except FileNotFoundError as error:
        raise ValueError(f"Snapshot file was not found: {path}") from error

    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        payload = json.loads(raw.decode(encoding))
    except UnicodeDecodeError as error:
        raise ValueError(f"Snapshot file has an unsupported text encoding: {path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Snapshot file is not valid JSON: {path}") from error

    if not isinstance(payload, dict):
        raise ValueError(f"Snapshot must be a JSON object: {path}")
    for field in ("hotspot_host", "hotspot_active"):
        if not isinstance(payload.get(field), list):
            raise ValueError(f"Snapshot has no valid {field} list: {path}")
    return payload


def state(snapshot: dict[str, Any]) -> tuple[bool, bool]:
    """Return (in host table, in active table) for the client.

    A device that only joined the Wi-Fi is in `host`; a logged-in guest is in both.
    """
    return bool(snapshot["hotspot_host"]), bool(snapshot["hotspot_active"])


def summarize(snapshot: dict[str, Any]) -> dict[str, bool]:
    """The same state as named booleans, for the report."""
    host_present, active_present = state(snapshot)
    return {"host_present": host_present, "active_present": active_present}


def main() -> int:
    """Compare both snapshots with the expected transition.

    Exit codes: 0 as expected, 1 not as expected, 2 unreadable snapshot.
    """
    options = parse_args()
    try:
        before = load_snapshot(options.before)
        after = load_snapshot(options.after)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2

    expected_before, expected_after = EXPECTED_STATES[options.expect]
    before_state = state(before)
    after_state = state(after)
    report = {
        "expectation": options.expect,
        "before": summarize(before),
        "after": summarize(after),
        "expected_before": {
            "host_present": expected_before[0],
            "active_present": expected_before[1],
        },
        "expected_after": {
            "host_present": expected_after[0],
            "active_present": expected_after[1],
        },
        "matches_expectation": before_state == expected_before and after_state == expected_after,
        "sensitive_values_recorded": False,
    }
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    print(rendered, end="")

    if options.output:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(rendered, encoding="utf-8")

    return 0 if report["matches_expectation"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
