# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# NAT, guest filter, FastTrack and services. See docs/02 and 03.

/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="lab: masquerade"
# Skip the line above if your configuration already masquerades on the WAN.

# Order matters: accept the portal first, then drop the management network.
/ip firewall filter add chain=forward in-interface=<GUEST_BRIDGE> dst-address=<PORTAL_IP> protocol=tcp dst-port=80,3000 action=accept comment="lab: guest to portal"
/ip firewall filter add chain=forward in-interface=<GUEST_BRIDGE> dst-address=192.168.88.0/24 action=drop comment="lab: guest to management"
# Check with "/ip firewall filter print" that no earlier rule accepts this traffic.

# The default FastTrack rule would skip the per-guest queues.
/ip firewall filter set [find comment="defconf: fasttrack"] in-interface=!<GUEST_BRIDGE> out-interface=!<GUEST_BRIDGE>

# WARNING: the rules above filter forwarded traffic only. They do not stop guests from
# reaching the router itself (WinBox, SSH, WebFig) or being routed into the tunnel.
# Suggested hardening, NOT tested in the lab. HotSpot adds its own dynamic input rules:
# check the order with "/ip firewall filter print dynamic" and test a guest login afterwards.
# /ip firewall filter add chain=input in-interface=<GUEST_BRIDGE> protocol=udp dst-port=53 action=accept comment="lab: guest dns udp"
# /ip firewall filter add chain=input in-interface=<GUEST_BRIDGE> dst-address=10.42.0.1 protocol=tcp dst-port=53,80 action=accept comment="lab: guest dns and login"
# /ip firewall filter add chain=input in-interface=<GUEST_BRIDGE> action=drop comment="lab: guest to router"
# /ip firewall filter add chain=forward in-interface=<GUEST_BRIDGE> out-interface=wg-lab action=drop comment="lab: guest to tunnel"
# Port 80 on the router is also WebFig. Close it if you do not use it: /ip service set www disabled=yes

# Close services you do not use.
/ip service set telnet disabled=yes
/ip service set ftp disabled=yes
# Limit the ones you keep, for example: /ip service set winbox,ssh address=192.168.88.0/24
