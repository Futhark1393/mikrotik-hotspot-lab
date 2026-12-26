# 03. Guest isolation

## What

Two separate measures:

1. `default-forwarding=no` on the guest virtual AP, so that wireless clients cannot reach each other.
2. A forward drop rule from the guest bridge to the management network, with one exception for the portal.

## Where

[routeros/dhcp-dns.rsc](../routeros/dhcp-dns.rsc) (AP) and [routeros/firewall.rsc](../routeros/firewall.rsc) (filter).

## Why

Guests are unknown devices. They should reach the internet and the portal, not each other and not the management side.

## How we verified it

No recorded test result for client-to-client or guest-to-management isolation. Test it yourself with two guest devices before relying on it.

## What went wrong

Putting the drop rule before the portal accept rule made the portal unreachable. See [02](02-dhcp-nat-firewall.md).

Note: the two measures above do not cover traffic from guests to the router itself (input chain). No rule for that was recorded in the lab. [firewall.rsc](../routeros/firewall.rsc) lists untested suggestions as comments.
