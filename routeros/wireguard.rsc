# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# WireGuard from the router (10.66.0.2) to the server (10.66.0.1). See docs/05.
# The router starts the connection, so the site needs no inbound port.

/interface wireguard add name=wg-lab comment="lab: tunnel to server"
# Read this router's public key and add it on the server:
# /interface wireguard print

# persistent-keepalive is a common value for a peer behind NAT; adjust as needed.
/interface wireguard peers add interface=wg-lab public-key="<SERVER_PUBLIC_KEY>" endpoint-address=<SERVER_HOST> endpoint-port=<SERVER_WG_PORT> allowed-address=10.66.0.1/32 persistent-keepalive=25s
/ip address add address=10.66.0.2/24 interface=wg-lab comment="lab: tunnel"

# Accept only the API and ICMP from the server, drop the rest.
/ip firewall filter add chain=input in-interface=wg-lab src-address=10.66.0.1 protocol=tcp dst-port=8728 action=accept comment="lab-wg: api"
/ip firewall filter add chain=input in-interface=wg-lab src-address=10.66.0.1 protocol=icmp action=accept comment="lab-wg: ping"
/ip firewall filter add chain=input in-interface=wg-lab action=drop comment="lab-wg: drop rest"

# IMPORTANT: the default configuration ends the input chain with a drop for everything
# that is not LAN, and wg-lab is not LAN. Without this move the API stays unreachable:
# /ip firewall filter move [find comment~"^lab-wg:"] destination=[find comment="defconf: drop all not coming from LAN"]
