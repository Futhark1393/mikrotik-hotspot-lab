#!/bin/zsh
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"

python3 scripts/pre_auth_capture_report.py --output reports/pre-auth-latest.json
echo "Saved sanitised pre-auth report locally. Publish it only after normal HotSpot login."
