#!/usr/bin/env python3
"""Read-only snapshot of one test client's RouterOS HotSpot state.

This script deliberately never changes RouterOS configuration or HotSpot
sessions.  It is intended to be run immediately before and after a manual
login from a device connected to the lab SSID.

Example:
    python scripts/mikrotik_hotspot_probe.py \
        --host 192.168.88.1 --username lab-observer --client-ip 10.42.0.254

The password is requested interactively.  To use a secret manager or a CI
secret, set LAB_ROUTER_PASSWORD instead; do not put credentials in a
command line or commit them to this repository.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any

import routeros_api


RESOURCE_FIELDS = ("version", "board-name", "uptime", "cpu-load", "free-memory")
HOST_FIELDS = (
    "address",
    "mac-address",
    "server",
    "uptime",
    "bytes-in",
    "bytes-out",
    "idle-time",
    "found-by",
)
ACTIVE_FIELDS = (
    "user",
    "address",
    "mac-address",
    "server",
    "uptime",
    "session-time-left",
    "idle-time",
    "bytes-in",
    "bytes-out",
    "packets-in",
    "packets-out",
    "login-by",
)


def parse_args() -> argparse.Namespace:
    """Read the command-line options. The password is not one of them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="RouterOS management IP or DNS name")
    parser.add_argument("--username", required=True, help="Read-only RouterOS API user")
    parser.add_argument("--client-ip", required=True, help="Lab client IP to inspect")
    parser.add_argument("--port", type=int, default=8728, help="RouterOS API port (default: 8728)")
    parser.add_argument(
        "--samples",
        type=int,
        default=1,
        help="Number of read-only system-resource samples to take (default: 1)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2,
        help="Seconds between resource samples (default: 2)",
    )
    parser.add_argument(
        "--use-ssl",
        action="store_true",
        help="Use RouterOS API-SSL (normally port 8729)",
    )
    parser.add_argument(
        "--verify-ssl",
        action="store_true",
        help="Verify the RouterOS TLS certificate (use once a trusted certificate exists)",
    )
    return parser.parse_args()


def select_fields(records: list[dict[str, Any]], fields: tuple[str, ...]) -> list[dict[str, str]]:
    """Keep only the listed fields that the router actually returned, as text."""
    return [
        {field: str(record[field]) for field in fields if record.get(field) is not None}
        for record in records
    ]


def main() -> int:
    """Read router load and the client's host/active entries, then print JSON.

    Only `get` calls are made. The output holds the client's IP and MAC: keep it
    local. Exit codes: 0 ok, 1 the API call failed, 2 bad option or no password.
    """
    args = parse_args()
    if args.samples < 1 or args.interval < 0:
        print("--samples must be at least 1 and --interval cannot be negative.", file=sys.stderr)
        return 2

    password = os.environ.get("LAB_ROUTER_PASSWORD") or getpass.getpass(
        "RouterOS API password: "
    )
    if not password:
        print("Password is required.", file=sys.stderr)
        return 2

    pool = routeros_api.RouterOsApiPool(
        args.host,
        username=args.username,
        password=password,
        port=args.port,
        use_ssl=args.use_ssl,
        ssl_verify=args.verify_ssl,
        plaintext_login=True,  # the only login method since RouterOS 6.43
    )
    try:
        api = pool.get_api()
        resource_api = api.get_resource("/system/resource")
        resource = []
        for sample_number in range(args.samples):
            resource.extend(resource_api.get())
            if sample_number < args.samples - 1:
                time.sleep(args.interval)
        hosts = api.get_resource("/ip/hotspot/host").get(address=args.client_ip)
        active = api.get_resource("/ip/hotspot/active").get(address=args.client_ip)
    except Exception as exc:
        print(f"RouterOS read-only probe failed: {exc}", file=sys.stderr)
        return 1
    finally:
        pool.disconnect()

    snapshot = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "client_ip": args.client_ip,
        "router": select_fields(resource, RESOURCE_FIELDS),
        "hotspot_host": select_fields(hosts, HOST_FIELDS),
        "hotspot_active": select_fields(active, ACTIVE_FIELDS),
    }
    print(json.dumps(snapshot, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
