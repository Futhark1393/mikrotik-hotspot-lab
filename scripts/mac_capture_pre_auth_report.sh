#!/bin/zsh
# Write the sanitised pre-login report to reports/pre-auth-latest.json.
# Usage: zsh scripts/mac_capture_pre_auth_report.sh
# Run it on a client that joined the guest SSID but has NOT logged in yet.
# It is a shortcut for pre_auth_capture_report.py with a fixed output path.
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"

python3 scripts/pre_auth_capture_report.py --output reports/pre-auth-latest.json
echo "Saved sanitised pre-auth report locally. Publish it only after normal HotSpot login."
