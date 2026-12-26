# 01. Topology

## What

One hAP lite with a WAN port, a management network and a separate guest network.

| Part | Value |
|---|---|
| Device | MikroTik hAP lite: single core, 32 MB RAM, 10/100 ports, 2.4 GHz radio |
| RouterOS | 7.20.6 |
| WAN | `ether1`, DHCP client, behind another NAT |
| Management bridge | `192.168.88.0/24`: `ether2`-`ether4` and `wlan1` (management SSID) |
| Guest bridge | `10.42.0.0/24`, router at `10.42.0.1`, virtual AP on the same radio |

## Where

Bridges, the virtual AP and addresses on the router. Example: [routeros/dhcp-dns.rsc](../routeros/dhcp-dns.rsc).

## Why

Guests and management are two networks, so that the firewall can treat them differently. See [03](03-guest-isolation.md).

Changes were made in WinBox or the terminal with Safe Mode on, so that a lock-out rolls back.

## How we verified it

The RouterOS upgrade was checked by the configuration surviving a reboot. No separate test of the topology is recorded.

## What went wrong

- RouterOS 6.49.21, as delivered, lost its configuration on every reboot. A Netinstall to 7.20.6 made it persistent.
- The hAP lite has no battery-backed clock. The clock drifts after a reboot, so an NTP client is needed, above all for log records.
- `wlan1` with `channel-width=20mhz` was noted as more stable than 40 MHz on a crowded 2.4 GHz band. This is a recommendation; it was not measured.
