# 02. DHCP, DNS, NAT and firewall

## What

- A DHCP pool on the guest bridge.
- Masquerade out of `ether1`.
- A forward filter: allow guests to the portal host on TCP 80 and 3000, then drop guests to the management network.
- FastTrack limited to non-guest traffic.

## Where

[routeros/dhcp-dns.rsc](../routeros/dhcp-dns.rsc) and [routeros/firewall.rsc](../routeros/firewall.rsc).

## Why

- **Rule order.** The accept rule for the portal must come before the drop rule. In the other order the portal is unreachable.
- **Two permissions.** The HotSpot walled garden is a separate permission from the forward filter. The portal needs both.
- **FastTrack.** Fast-tracked connections skip the simple queues that HotSpot creates per guest.
- **Services.** Unused `/ip service` entries should be closed. In the lab `telnet` and FTP were open to every address.

## How we verified it

Speed test on a guest with a 2M/2M profile:

| State | Download | Upload |
|---|---|---|
| Default FastTrack rule | 50-60 Mbps | 30-40 Mbps |
| Guest bridge excluded from FastTrack | about 2 Mbps | see below |

In the retest the speed-test app showed upload falling from 9 to 6 Mbps. The router queue was dropping packets in both directions, so the remaining upload difference was most likely the app measuring on the phone side. This is probable, not proven.

## What went wrong

### No captive portal prompt

The DHCP network had `dns-none=yes`. Phones got no resolver, and the native "sign in to network" prompt never appeared.

Fix: `dns-none=no dns-server=10.42.0.1`. After that the native prompt worked.

### Speed limits had no effect

The default `defconf: fasttrack` rule had no interface condition. Established guest connections skipped the queues.

Fix: `in-interface=!<GUEST_BRIDGE> out-interface=!<GUEST_BRIDGE>` on the FastTrack rule. Management traffic stays fast-tracked and guest traffic goes through the queues.

Cost: without FastTrack this CPU limits total guest traffic to roughly 30-60 Mbps.
