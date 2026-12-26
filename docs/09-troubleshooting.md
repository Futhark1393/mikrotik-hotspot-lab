# 09. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Configuration is gone after every reboot | RouterOS 6.49.21 as delivered on this unit | Netinstall 7.20.6 |
| No "sign in to network" prompt on phones | DHCP network had `dns-none=yes` | `dns-none=no dns-server=10.42.0.1` |
| Portal is unreachable from the guest network | Drop rule to the management network is above the portal accept rule, or the walled garden entry is missing | Accept first, then drop; add both permissions ([02](02-dhcp-nat-firewall.md)) |
| Guest is much faster than the profile limit | `defconf: fasttrack` matches guest traffic and skips the queues | Exclude the guest bridge in both directions |
| Total guest traffic tops out around 30-60 Mbps | CPU limit without FastTrack | Expected on this hardware |
| Upload and download limits look swapped | `rate-limit` is rx/tx from the router's side: guest upload/download | Swap the values |
| `no chap for http-chap login method`, guest returns to the portal | Page was open longer than `idle-timeout 5m`; the challenge expired | Portal retries once with the new challenge ([04](04-hotspot-captive-portal.md)) |
| Disconnected guest is online again at once | Saved mac-cookie, or a `bypassed` ip-binding | Remove the cookie too; check `ip-binding` |
| Router CPU at 100% | Several API sessions at once, some left by timeouts | One lock and one connection per router ([05](05-api-user-wireguard.md)) |
| "out of memory", "kernel failure", API timeouts | Mangle rules with `log=yes` logging every packet | Remove them; no per-packet logging; comment automated rules |
| `unknown parameter comment` on a traffic-flow target | RouterOS 7.20 has no such property | Identify the target by address and port |
| Log times are wrong after a reboot | No battery-backed clock | Configure the NTP client |
| `telnet` and FTP answer from any address | Unused services left on | Disable them in `/ip service` |
| Time-stamp request rejected, failInfo 3,4 | Request differed from what the service expects | Policy OID, 160-bit nonce, SHA-256 without parameters, 8-byte salt and 16-byte IV ([07](07-time-stamps.md)) |
| `openssl ts -verify` fails | Verifying against the older test root | Use the root that the stamp's certificate chains to |
