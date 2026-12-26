# scripts

HotSpot test tools. Seven Python tools and two small macOS shell scripts. Run them from the repository root, only on a network you are allowed to test.

Background and the portal contract: [docs/08](../docs/08-testing-packet-capture.md).

## Which one do I need?

| Question | Tool | Run it from |
|---|---|---|
| Does the router redirect a new client? | `captive_portal_http_probe.py` | guest Wi-Fi, before login |
| What does the login page hand to the portal? | `portal_handoff_inspect.py` | guest Wi-Fi, before login |
| Both of the above, safe to share | `pre_auth_capture_report.py` | guest Wi-Fi, before login |
| Does a full login work? | `hotspot_e2e_login.py` | guest Wi-Fi |
| What does the router know about this client? | `mikrotik_hotspot_probe.py` | management network |
| Did the client really log in or out? | `compare_hotspot_snapshots.py` | anywhere, offline |
| What happened on the wire? | `mac_capture_e2e_pcap.sh`, `sanitise_pcap_summary.py` | guest Wi-Fi (macOS) |

Only `mikrotik_hotspot_probe.py` needs a package: `python -m pip install -r requirements.txt`. The others use the standard library. `sanitise_pcap_summary.py` also needs `tcpdump`.

## Tools

### captive_portal_http_probe.py

Sends one HTTP GET and shows the first answer without following a redirect. Before login you expect a redirect to the router's `/login`. HTTPS is refused on purpose: a router cannot redirect it cleanly.

```bash
python scripts/captive_portal_http_probe.py --output snapshots/pre-login.json
```

The `location` header can hold client details. Keep the output local.

### portal_handoff_inspect.py

Reads the login page and prints the form that the browser would send to the portal. Nothing is submitted. The CHAP challenge is hidden, but MAC and IP are printed. Keep the output local.

```bash
python scripts/portal_handoff_inspect.py --router-login http://10.42.0.1/login
```

### pre_auth_capture_report.py

Runs both checks and writes only yes/no answers, status codes, times and field names. This is the version meant for sharing.

```bash
python scripts/pre_auth_capture_report.py
```

Look for `redirect_is_router_login: true` and `redirect_form_found: true`.

### hotspot_e2e_login.py

Plays the part of the guest's browser: read the form, log in at the portal, compute the CHAP response, send it to the router, then open a normal page. Without `--execute` it stops after reading the form. The password is always prompted.

```bash
python scripts/hotspot_e2e_login.py --api-base http://<PORTAL_HOST>/api/v1 --execute
```

A login worked if `post_auth_http.still_redirects_to_login` is `false`. Exit code 0 only means that all steps ran.

### mikrotik_hotspot_probe.py

Reads three things over the RouterOS API and changes nothing: router load, the client's entry in `/ip hotspot host` and in `/ip hotspot active`.

```bash
python scripts/mikrotik_hotspot_probe.py --host 192.168.88.1 --username <API_USER> --client-ip <CLIENT_IP> > snapshots/before.json
```

The output holds MAC, IP and user name. Keep it local.

### compare_hotspot_snapshots.py

Compares two files from the tool above. `host` means "the device is on the network", `active` means "the guest is logged in".

| `--expect` | Before | After |
|---|---|---|
| `login` | host only | host and active |
| `logout` | host and active | host only |

```bash
python scripts/compare_hotspot_snapshots.py --before snapshots/before.json --after snapshots/after.json --expect login
```

Exit code 0: as expected. 1: not as expected. 2: a file could not be read.

### mac_capture_e2e_pcap.sh

Records the packets of one login test with tcpdump. **The capture holds the login in readable form.** It stays in `captures/`, which Git ignores.

```bash
zsh scripts/mac_capture_e2e_pcap.sh http://<PORTAL_HOST>/api/v1 en0
```

### sanitise_pcap_summary.py

Turns a capture into packet and byte counts per direction, without addresses or content.

```bash
python3 scripts/sanitise_pcap_summary.py captures/e2e-<STAMP>.pcap --client-ip <CLIENT_IP> --api-host <PORTAL_IP>
```

### mac_capture_pre_auth_report.sh

A shortcut for `pre_auth_capture_report.py` with a fixed output path.

## Limits

These scripts have no unit tests. They were written for one lab and one portal.
