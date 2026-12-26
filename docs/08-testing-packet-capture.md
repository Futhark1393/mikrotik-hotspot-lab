# 08. Testing and packet capture

## What

| Tool | What it does |
|---|---|
| [captive_portal_http_probe.py](../scripts/captive_portal_http_probe.py) | One HTTP GET, redirect not followed. Options: `--url`, `--timeout`, `--output` |
| [portal_handoff_inspect.py](../scripts/portal_handoff_inspect.py) | Reads the login page, lists the handoff fields, submits nothing. Options: `--router-login`, `--destination`, `--timeout` |
| [pre_auth_capture_report.py](../scripts/pre_auth_capture_report.py) | Sanitised report of the state before login. Options: `--destination`, `--router-login`, `--timeout`, `--output` |
| [hotspot_e2e_login.py](../scripts/hotspot_e2e_login.py) | Full login with a test account when `--execute` is given |
| [mikrotik_hotspot_probe.py](../scripts/mikrotik_hotspot_probe.py) | Read-only snapshot of one client over the API |
| [compare_hotspot_snapshots.py](../scripts/compare_hotspot_snapshots.py) | Checks a login or logout transition between two snapshots |
| [mac_capture_e2e_pcap.sh](../scripts/mac_capture_e2e_pcap.sh) | tcpdump around one login test (macOS) |
| [mac_capture_pre_auth_report.sh](../scripts/mac_capture_pre_auth_report.sh) | Runs the pre-login report |
| [sanitise_pcap_summary.py](../scripts/sanitise_pcap_summary.py) | Packet and byte counts from a PCAP, without addresses |

Options of `hotspot_e2e_login.py`: `--api-base` (required), `--login-path`, `--portal-path`, `--router-login`, `--destination`, `--username`, `--execute`, `--terms-accepted`, `--data-sharing-consent`, `--timeout`, `--report`. The password is always prompted. The script sends the CHAP response as a GET query, a browser form would POST it.

Options of `mikrotik_hotspot_probe.py`: `--host`, `--username`, `--client-ip` (all required), `--port`, `--samples`, `--interval`, `--use-ssl` (use it with `--port 8729`), `--verify-ssl`. The password comes from `LAB_ROUTER_PASSWORD` or a prompt.

## Where

On a client connected to the guest SSID, except the API probe, which runs from the management network. A macOS laptop was the test client.

The login test assumes this portal contract:

- the handoff form posts to a path that starts with `/guest-login/<SITE_CODE>`,
- `POST <api-base>/hotspot/login/` takes JSON with `login_type`, `branch_code` (the site code), `username`, `password`, `terms_accepted`, `data_sharing_consent`,
- the answer holds `success`, `username` and `password` for the router login.

## Why

To check the captive portal flow from the client side, and to have results that can be shared without credentials or addresses.

## How we verified it

The scripts in `scripts/` have no unit tests.

## What went wrong

Login over plain HTTP is visible in a capture, so captures are secrets. Raw captures were never committed, only sanitised summaries.

Not every output is sanitised: `portal_handoff_inspect.py` hides the CHAP challenge but prints the other field values, including MAC and IP. Snapshots from `mikrotik_hotspot_probe.py` hold addresses, MAC, user name and traffic counters. Keep both local.
