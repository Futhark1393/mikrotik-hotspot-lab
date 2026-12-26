# Decision records

Where no reason was written down, the record says so.

## 1. RouterOS 7.20.6 by Netinstall

- Context: 6.49.21 as delivered lost its configuration on every reboot.
- Decision: Netinstall to 7.20.6.
- Consequence: configuration is persistent.

## 2. Safe Mode for changes

- Context: a wrong rule can lock the administrator out.
- Decision: make changes with Safe Mode on.
- Consequence: a lock-out rolls back.

## 3. Separate guest network on a virtual AP

- Context: one radio; guests must be kept apart from management.
- Decision: a guest bridge with its own subnet, a virtual AP with `default-forwarding=no`.
- Consequence: wireless guests should not reach each other, and a forward rule covers the management network. Neither was recorded as tested, and access to the router itself is not covered ([03](03-guest-isolation.md)).

## 4. Allow the portal before blocking management

- Context: the portal needs to be reachable from the guest network.
- Decision: accept guest to portal (TCP 80, 3000) first, then drop guest to management. Add a walled garden entry as well.
- Consequence: the order of the rules matters and must be preserved.

## 5. Exclude guests from FastTrack

- Context: FastTrack skipped the per-guest queues.
- Decision: `in-interface=!<GUEST_BRIDGE> out-interface=!<GUEST_BRIDGE>` on the FastTrack rule.
- Consequence: limits work; total guest traffic is limited by the CPU to roughly 30-60 Mbps.

## 6. 20 MHz channel width

- Context: crowded 2.4 GHz band.
- Decision: noted `channel-width=20mhz` as the recommendation.
- Consequence: not measured.

## 7. External portal with HTTP CHAP

- Context: guests register on a portal that is not on the router.
- Decision: the router page only hands over; the browser posts the CHAP response back. No TLS on the router (reason not recorded).
- Consequence: the login page is plain HTTP, a known limitation.

## 8. One retry after a rejected CHAP login

- Context: an old page carries an expired challenge.
- Decision: the portal keeps the submitted login for 2 minutes and retries once with the new challenge.
- Consequence: a second refusal is shown as an error.

## 9. Disconnect removes the cookie too

- Context: the mac-cookie logged the device back in.
- Decision: remove the active session and the cookie.
- Consequence: the guest has to log in again.

## 10. One connection and one lock per router

- Context: parallel API sessions drove the router to 100% CPU.
- Decision: a Redis lock and a single persistent connection per router, `.proplist`, no write without a change.
- Consequence: polling gives way to other work; actions may wait up to 30 s.

## 11. Comments on automated rules, no per-packet logging

- Context: uncommented rules with `log=yes` exhausted memory and were not cleaned up.
- Decision: every automated rule gets a comment; nothing logs per packet.
- Consequence: rules can be traced to their owner.

## 12. Separate API user group

- Context: the API user was in `full` and could log in from anywhere.
- Decision: own group with `read,write,test,api`, plus an address restriction.
- Consequence: a remote reboot is not possible without adding `reboot`.

## 13. WireGuard initiated by the router

- Context: unencrypted API, router behind NAT.
- Decision: a tunnel from the router to the server instead of a port forward.
- Consequence: no inbound port at the site. Tunnel traffic is small, but the CPU was at 95% when measured.

## 14. IPFIX with NAT events

- Context: many guests share one public address.
- Decision: export NAT events for the guest bridge to a collector over the tunnel. Active flow timeout 1m, inactive 15s (reason for the values not recorded).
- Consequence: sensitive data is collected; access must be restricted. Targets are recognised by address and port, not by comment.

## 15. Do not pin the TSA certificate

- Context: verification failed when the certificate chain had moved to a new root.
- Decision: take the certificate from the stamp and verify it up to the trusted root.
- Consequence: verification keeps working when the service changes its certificate, as long as the root is trusted.

## 16. Never commit raw captures

- Context: login over plain HTTP is visible in a capture.
- Decision: commit only sanitised summaries.
- Consequence: raw files stay on the machine that made them.

## 17. Sustained rate is a third of the profile speed

- Context: the total line speed is split between the guests, and the hAP lite has one small core.
- Decision: start from the burst example in the MikroTik documentation. The profile speed is only the burst rate; the sustained rate is a third of it.
- Consequence: short loads such as a web page are fast, long downloads are slower. The effect on the CPU was not measured.
