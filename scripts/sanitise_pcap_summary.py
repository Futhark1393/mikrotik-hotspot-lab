#!/usr/bin/env python3
"""Summarise an existing lab PCAP without exposing packet payloads or IPs.

The parser invokes local tcpdump only for packet metadata. It writes aggregate
packet and TCP-payload-byte counts for the RouterOS and portal API flows; it
does not retain addresses, ports chosen by the client, HTTP paths, credentials,
or CHAP values.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


LINE = re.compile(
    r"\bIP\s+(?P<src>\d{1,3}(?:\.\d{1,3}){3})\.(?P<src_port>\d+)\s+>\s+"
    r"(?P<dst>\d{1,3}(?:\.\d{1,3}){3})\.(?P<dst_port>\d+):\s+tcp\s+(?P<bytes>\d+)"
)


def parse_args() -> argparse.Namespace:
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcap", type=Path, help="Local raw PCAP; it is never modified.")
    parser.add_argument("--client-ip", required=True, help="Lab client IP; omitted from output.")
    parser.add_argument("--router-host", default="10.42.0.1", help="RouterOS host; omitted from output.")
    parser.add_argument("--api-host", required=True, help="portal API host; omitted from output.")
    parser.add_argument("--report", type=Path, default=Path("reports/pcap-flow-summary.json"))
    return parser.parse_args()


def endpoint_for(source: str, destination: str, options: argparse.Namespace) -> str | None:
    """Name the direction of a packet, or None if it is not one of our two flows."""
    endpoints = {options.router_host: "routeros", options.api_host: "portal_api"}
    if source == options.client_ip and destination in endpoints:
        return f"client_to_{endpoints[destination]}"
    if destination == options.client_ip and source in endpoints:
        return f"{endpoints[source]}_to_client"
    return None


def main() -> int:
    """Let tcpdump read the capture, then count packets and bytes per direction.

    Exit codes: 0 report written, 1 tcpdump could not read the file, 2 file or
    tcpdump missing.
    """
    options = parse_args()
    if not options.pcap.is_file():
        print("PCAP file was not found.", file=sys.stderr)
        return 2
    try:
        result = subprocess.run(
            ["tcpdump", "-nn", "-q", "-r", str(options.pcap)],
            check=True, text=True, capture_output=True,
        )
    except FileNotFoundError:
        print("tcpdump is required locally to read this PCAP.", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as error:
        print(f"tcpdump could not read the PCAP: {error.stderr.strip()}", file=sys.stderr)
        return 1

    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"packets": 0, "tcp_payload_bytes": 0})
    parsed_packets = 0
    for line in result.stdout.splitlines():
        match = LINE.search(line)
        if not match:
            continue
        parsed_packets += 1
        direction = endpoint_for(match["src"], match["dst"], options)
        if direction:
            counts[direction]["packets"] += 1
            counts[direction]["tcp_payload_bytes"] += int(match["bytes"])

    report = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "stage": "pcap_flow_summary",
        "raw_pcap_retained_locally": True,
        "sensitive_values_recorded": False,
        "tcpdump_packets_parsed": parsed_packets,
        "flows": dict(sorted(counts.items())),
    }
    options.report.parent.mkdir(parents=True, exist_ok=True)
    options.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Sanitised PCAP flow summary written to {options.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
