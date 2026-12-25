# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# Guest bridge, virtual AP, DHCP and DNS. See docs/01, 02 and 03.

/interface bridge add name=<GUEST_BRIDGE> comment="lab: guest bridge"

# Virtual AP on the same radio. default-forwarding=no: clients cannot reach each other.
/interface wireless add name=<GUEST_WLAN> master-interface=wlan1 mode=ap-bridge ssid="<GUEST_SSID>" default-forwarding=no disabled=no
/interface bridge port add bridge=<GUEST_BRIDGE> interface=<GUEST_WLAN>

/ip address add address=10.42.0.1/24 interface=<GUEST_BRIDGE> comment="lab: guest gateway"
/ip pool add name=guest-pool ranges=<POOL_FIRST>-<POOL_LAST>
/ip dhcp-server add name=guest-dhcp interface=<GUEST_BRIDGE> address-pool=guest-pool disabled=no

# dns-none=yes here means: no resolver, and no captive portal prompt on phones.
/ip dhcp-server network add address=10.42.0.0/24 gateway=10.42.0.1 dns-server=10.42.0.1 dns-none=no comment="lab: guest network"

# The router now answers DNS on every interface. The default configuration drops it on the
# WAN side; without that rule you would run an open resolver.
/ip dns set allow-remote-requests=yes

# No battery-backed clock on hAP lite: keep time with NTP.
/system ntp client set enabled=yes servers=<NTP_SERVER>
