# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# HotSpot with an external portal. See docs/04.
# The handoff login page is a file in the router's HotSpot folder (not included).

# mac-cookie logs a known MAC address back in. On an open network a copied MAC can take that over.
/ip hotspot profile add name=hsprof1 hotspot-address=10.42.0.1 login-by=http-chap,cookie,mac-cookie
/ip hotspot add name=hotspot1 interface=<GUEST_BRIDGE> profile=hsprof1 address-pool=guest-pool idle-timeout=5m disabled=no

# Needed in addition to the forward filter rule. One rule per port.
/ip hotspot walled-garden ip add action=accept dst-address=<PORTAL_IP> protocol=tcp dst-port=80 comment="lab: portal 80"
/ip hotspot walled-garden ip add action=accept dst-address=<PORTAL_IP> protocol=tcp dst-port=3000 comment="lab: portal 3000"

# rate-limit is rx/tx from the router's side = guest upload/download.
# Order of the values: sustained rate, burst rate, burst threshold, burst time.
# This is the 15/15 Mbps example: sustained 5M, burst 15M, threshold 3750k, time 16 s.
# Sustained is a third of the profile speed to protect the small CPU. See docs/04.
/ip hotspot user profile add name=<PROFILE_NAME> rate-limit="5M/5M 15M/15M 3750k/3750k 16/16"

# Disconnect a guest: remove the session AND the cookie.
# /ip hotspot active remove [find user="<USER>"]
# /ip hotspot cookie remove [find user="<USER>"]
