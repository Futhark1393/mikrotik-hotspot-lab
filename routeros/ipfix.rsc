# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# Export NAT events of the guest network to the collector. See docs/06.
# Undo with ipfix-undo.rsc.

/ip traffic-flow set enabled=yes interfaces=<GUEST_BRIDGE> active-flow-timeout=1m inactive-flow-timeout=15s
/ip traffic-flow ipfix set nat-events=yes
# No "comment" property on targets in 7.20: identify yours by address and port.
/ip traffic-flow target add dst-address=10.66.0.1 port=4739 version=ipfix
