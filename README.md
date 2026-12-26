# mikrotik-hotspot-lab

A guest Wi-Fi lab on a small MikroTik router: HotSpot with an external captive portal, per-guest speed limits, a locked-down RouterOS API over WireGuard, IPFIX NAT logging and RFC 3161 time stamps.

Turkish summary: [README.tr.md](README.tr.md)

This repository holds the notes, example router snippets and test tools from the lab. It is not a ready product. The external portal is not included.

## About this lab

I worked on this lab during an internship, and this repository is where I share what I learned. Much of it was new to me, so the notes also show what I got wrong and how I found out.

- **Anonymous on purpose.** The company, its product, its customers and its sites are not named. Public addresses, network names and accounts are replaced by placeholders. The private addresses in the commands belong to the lab's internal network and cannot be reached from the internet.
- **Not an official publication.** It does not speak for the company, and it is not a description of its live systems.
- **Not everything is here.** The NAT log collector and the time-stamp client are described in [docs/06](docs/06-ipfix-nat-logging.md) and [docs/07](docs/07-time-stamps.md), but their code is not included: it overlaps with work done for the company.
- **Only what was done.** Where something was not tested, or the reason for a choice was not written down, the text says so.

## Hardware

- MikroTik hAP lite (single core, 32 MB RAM, 10/100 ports, 2.4 GHz radio)
- RouterOS 7.20.6
- A macOS laptop as the test client

## Topology

```mermaid
flowchart TB
    NET["Internet"] --- NAT["Upstream network (another NAT)"]
    NAT --- WAN["ether1: WAN, DHCP client"]
    subgraph R["hAP lite, RouterOS 7.20.6"]
        WAN
        MB["Management bridge 192.168.x.x<br/>ether2-4, wlan1"]
        GB["Guest bridge 10.42.x.x<br/>virtual AP, HotSpot"]
        WG["WireGuard 10.66.x.x"]
    end
    MB --- PC["Management PC"]
    MB --- P["External portal (HTTP 80, 3000)"]
    GB --- G["Guest devices"]
    WG -. "tunnel: API 8728, IPFIX 4739" .- S["Server 10.66.x.x"]
```

The position of the portal host follows from the firewall rule order: it has to be allowed before guests are blocked from the management network. See [docs/02](docs/02-dhcp-nat-firewall.md).

## What is in each folder

| Folder | Content |
|---|---|
| [docs/](docs/) | Chapters 01-09 and [decision records](docs/decisions.md) |
| [routeros/](routeros/README.md) | Commented example `.rsc` snippets with placeholders |
| [scripts/](scripts/README.md) | HotSpot probes, login test, packet capture helpers |

Each code folder has its own README that explains every file in it: what it does, how to run it and what its output means.

## Quick start

CI checks with Python 3.12 that the scripts compile. Use these tools only on equipment and accounts you are allowed to test.

### HotSpot probes (from a client on the guest SSID)

```bash
# Look at the router's handoff form. Nothing is submitted.
# The output can contain the client's MAC and IP address: keep it local.
python scripts/portal_handoff_inspect.py --router-login http://10.42.0.1/login

# First HTTP response before login (redirect not followed)
python scripts/captive_portal_http_probe.py --output snapshots/pre-login.json

# Sanitised pre-login report (default: reports/pre-auth-latest.json)
python scripts/pre_auth_capture_report.py

# Login test. Without --execute only the handoff is inspected.
python scripts/hotspot_e2e_login.py --api-base http://<PORTAL_HOST>/api/v1
python scripts/hotspot_e2e_login.py --api-base http://<PORTAL_HOST>/api/v1 --execute
```

The login test expects a portal that behaves like ours. See [docs/08](docs/08-testing-packet-capture.md).

### Router state (from the management network)

```bash
python -m pip install -r requirements.txt
# Password is prompted, or read from LAB_ROUTER_PASSWORD.
python scripts/mikrotik_hotspot_probe.py --host 192.168.88.1 --username <API_USER> --client-ip <CLIENT_IP> > snapshots/before.json
# ...log in on the client, take snapshots/after.json the same way, then:
python scripts/compare_hotspot_snapshots.py --before snapshots/before.json --after snapshots/after.json --expect login
```

Create the `snapshots/` folder first. It is ignored by Git.

### Packet capture (macOS)

```bash
zsh scripts/mac_capture_e2e_pcap.sh http://<PORTAL_HOST>/api/v1 en0
python3 scripts/sanitise_pcap_summary.py captures/e2e-<STAMP>.pcap --client-ip <CLIENT_IP> --api-host <PORTAL_IP>
```

## What went wrong

- [Guests with a 2M/2M limit measured 50-60 Mbps down](docs/02-dhcp-nat-firewall.md#what-went-wrong): the default FastTrack rule skipped the HotSpot queues.
- [Phones showed no "sign in to network" prompt](docs/02-dhcp-nat-firewall.md#what-went-wrong): the DHCP network handed out no DNS server.
- [`no chap for http-chap login method`](docs/04-hotspot-captive-portal.md#what-went-wrong): the CHAP challenge in an old page had expired.
- [Router at 100% CPU](docs/05-api-user-wireguard.md#what-went-wrong): several API sessions at once on a single small core.
- [Time-stamp server rejected every request](docs/07-time-stamps.md#what-went-wrong): we compared our request with the vendor client's request, locally.

More in the [troubleshooting table](docs/09-troubleshooting.md).

## Limits

- The login page on the router is plain HTTP: no `dns-name`, no TLS certificate. A packet capture of a login is a secret.
- RouterOS API port 8728 is not encrypted. Here it is only reached from the management side or through WireGuard.
- Without FastTrack this CPU limits total guest traffic to roughly 30-60 Mbps.
- IPFIX: router CPU load with export on was not recorded. The full look-up from a public address to a guest was not recorded with a real phone. The end-to-end test used a simulated router.
- Time stamps: only the test service and a test account were used. Live account and live roots were not tried.

## Safety notes

- The `.rsc` files are examples. Read them, replace the placeholders, and apply them in Safe Mode.
- Never commit captures, snapshots, reports, NAT logs, certificate folders or `.env` files. `.gitignore` covers the default output folders; still check `git status` before each commit.
- NAT logs contain destination addresses, which are sensitive personal data. Restrict access and log every look-up. This is not legal advice.

## License

[MIT](LICENSE)
