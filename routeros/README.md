# routeros

Example snippets for RouterOS 7.20, split by topic. They are not a full configuration and not an export of a real router.

## Before you use one

1. Read the file and the chapter it points to.
2. Replace every `<PLACEHOLDER>`. RouterOS rejects or misreads them if they stay.
3. Turn on Safe Mode, so that a lock-out is rolled back.
4. Paste line by line. Do not import the whole file.

## Files, in the order they build on each other

| File | What it sets up | Chapter |
|---|---|---|
| [dhcp-dns.rsc](dhcp-dns.rsc) | Guest bridge, virtual access point, address pool, DHCP, DNS, NTP | [01](../docs/01-topology.md), [02](../docs/02-dhcp-nat-firewall.md) |
| [firewall.rsc](firewall.rsc) | NAT, guest rules, FastTrack exception | [02](../docs/02-dhcp-nat-firewall.md), [03](../docs/03-guest-isolation.md) |
| [hotspot.rsc](hotspot.rsc) | HotSpot server, walled garden, speed profile | [04](../docs/04-hotspot-captive-portal.md) |
| [wireguard.rsc](wireguard.rsc) | Tunnel to the server and its input rules | [05](../docs/05-api-user-wireguard.md) |
| [api-user.rsc](api-user.rsc) | API user with few rights and fixed source addresses | [05](../docs/05-api-user-wireguard.md) |
| [ipfix.rsc](ipfix.rsc) | Export of NAT events to the collector | [06](../docs/06-ipfix-nat-logging.md) |
| [ipfix-undo.rsc](ipfix-undo.rsc) | Removes what `ipfix.rsc` added | [06](../docs/06-ipfix-nat-logging.md) |

## Things that are easy to get wrong

- **Order of firewall rules.** RouterOS uses the first rule that matches. Allow the portal first, then block the management network.
- **Speed values.** `rate-limit` is written from the router's side: guest upload first, then guest download.
- **WireGuard rules.** They must stand above the default drop rule. The command is at the end of `wireguard.rsc`.
- **Commented-out hardening.** The suggestions at the end of `firewall.rsc` were not tested in the lab.
