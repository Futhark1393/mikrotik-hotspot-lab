# 05. API user and WireGuard

## What

- A RouterOS API user in its own group with `read,write,test,api` and an address restriction.
- A WireGuard tunnel from the router to the server. Server `10.66.0.1`, router `10.66.0.2`.
- Server-side rules for talking to the router without overloading it.

## Where

[routeros/api-user.rsc](../routeros/api-user.rsc) and [routeros/wireguard.rsc](../routeros/wireguard.rsc). The server-side WireGuard configuration is not included.

## Why

- **Own group.** The API user had been in group `full` and could log in from any address. A remote reboot would also need the `reboot` policy.
- **Tunnel instead of port forward.** API port 8728 is not encrypted and the router sits behind NAT. The router starts the tunnel, so the site needs no inbound port.
- **Narrow access.** On the WireGuard interface only TCP 8728 and ICMP from `10.66.0.1` are accepted; the rest is dropped. The `/ip service` address list for `api` holds the management PC and `10.66.0.1/32`.

The server-side design that keeps the router responsive:

- one lock per router (Redis),
- a single persistent connection per router,
- `.proplist`, so that only the needed fields are read,
- no write when nothing changed,
- waiting rules: polling does not wait for the lock, a dashboard read waits at most 1 s, a user action up to 30 s,
- socket timeout 10 s, lock lifetime 120 s.

This server code is not part of the repository.

## How we verified it

No separate test result is recorded for the tunnel or the access restrictions. When measured, router CPU was at 95%: tunnel traffic is small, but this device runs at its limit.

## What went wrong

### 100% CPU from parallel API sessions

Minute polling, a dashboard and user actions opened several API sessions at once. Some were left behind by timeouts. This drove the router to 100% CPU. The server-side design above fixed it.

### Out of memory from logging rules

Mangle rules created with `log=yes` logged every packet of a bypassed device. The log showed "out of memory" and "kernel failure", and API operations timed out. The rules had no comment, so nobody could tell who had made them and they were not cleaned up.

Lesson: always set a comment on automated rules, and never log per packet on this device.
