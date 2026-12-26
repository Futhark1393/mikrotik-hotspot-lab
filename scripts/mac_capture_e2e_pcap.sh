#!/bin/zsh
# Capture one authorised E2E HotSpot test locally, then leave the raw PCAP out
# of Git. The capture includes login credentials and CHAP material on HTTP, so
# it is deliberately kept under captures/ (ignored) with owner-only access.
#
# Usage: zsh scripts/mac_capture_e2e_pcap.sh <portal-api-base> [interface]
# Needs: macOS, sudo for tcpdump, python3, and a client on the guest SSID.
#
# Steps:
#   1. Start tcpdump, limited to TCP traffic with the router and the portal.
#   2. Run hotspot_e2e_login.py --execute, which asks for the test account.
#   3. Wait 2 seconds for the last packets and stop tcpdump.
#   4. Write a text list of the packets, without their content.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <portal-api-base> [interface]" >&2
  exit 2
fi

api_base="$1"
interface="${2:-en0}"
router_host="10.42.0.1"
# Keep only the host name: remove the scheme, then the path, then the port.
api_host="${api_base#http://}"
api_host="${api_host#https://}"
api_host="${api_host%%/*}"
api_host="${api_host%%:*}"

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"
# Files made from here on are readable by the owner only.
umask 077
mkdir -p captures

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
pcap="captures/e2e-${stamp}.pcap"
summary="captures/e2e-${stamp}.packets.txt"
filter="tcp and (host ${router_host} or host ${api_host})"

echo "Capturing only this authorised lab flow on ${interface}."
echo "Raw PCAP stays local: ${pcap}"
sudo -v  # ask for the password now, not in the background job below
# -s 0: whole packets, -U: write at once, -Z: drop root after opening the interface.
sudo tcpdump -i "$interface" -nn -s 0 -U -w "$pcap" -Z "$(id -un)" "$filter" &
tcpdump_pid=$!

stop_capture() {
  if kill -0 "$tcpdump_pid" 2>/dev/null; then
    kill "$tcpdump_pid" 2>/dev/null || true
    wait "$tcpdump_pid" 2>/dev/null || true
  fi
}
# Also stop tcpdump when the login test fails or the user presses Ctrl+C.
trap stop_capture EXIT INT TERM

python3 scripts/hotspot_e2e_login.py --api-base "$api_base" --execute
sleep 2
stop_capture
trap - EXIT INT TERM

# -q prints packet metadata only: no HTTP headers, credentials, or CHAP hash.
sudo tcpdump -nn -q -r "$pcap" > "$summary"
chmod 600 "$pcap" "$summary"
echo "Local packet summary written to ${summary}"
echo "Do not commit or upload captures/. Publish only reports/e2e-login-latest.json if needed."
