# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# Undo ipfix.rsc. It also turns traffic flow off for any other use.

/ip traffic-flow target remove [find dst-address=10.66.0.1 port=4739]
/ip traffic-flow ipfix set nat-events=no
/ip traffic-flow set enabled=no
