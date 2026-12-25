# Example snippet, RouterOS 7.20. Read before use. Apply in Safe Mode.
# Replace every <PLACEHOLDER>. Not a full configuration.
# API user with limited rights and limited source addresses. See docs/05.
# Do not save this file with a real password in it.

/user group add name=<API_GROUP> policy=read,write,test,api comment="lab: api only"
# Add "reboot" to the policy only if you need remote reboot.
/user add name=<API_USER> group=<API_GROUP> address=<MGMT_PC_IP>/32,10.66.0.1/32 password="<API_PASSWORD>" comment="lab: api user"

# Port 8728 is not encrypted: management PC and tunnel peer only.
/ip service set api address=<MGMT_PC_IP>/32,10.66.0.1/32
