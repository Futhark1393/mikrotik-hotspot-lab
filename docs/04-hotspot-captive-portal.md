# 04. HotSpot and captive portal

## What

- HotSpot server `hotspot1` with profile `hsprof1`, `login-by=http-chap,cookie,mac-cookie`.
- The login page on the router only hands the guest over to an external portal.
- Per-guest speed limits from the HotSpot user profile.

## Where

[routeros/hotspot.rsc](../routeros/hotspot.rsc). The portal itself is not part of this repository.

The flow:

1. A guest opens a page and the router redirects to its `/login`.
2. That page submits a form to the external portal with: MAC, IP, link-login-only, CHAP id and CHAP challenge.
3. The portal registers the guest.
4. The browser posts the CHAP response to the router's `/login`.

A minimal handoff form looks like this. It is an illustration, not the lab's file. The field names are the ones the scripts read.

```html
<form name="redirect" action="http://<PORTAL_HOST>:3000/guest-login/<SITE_CODE>" method="post">
  <input type="hidden" name="mac" value="$(mac)">
  <input type="hidden" name="ip" value="$(ip)">
  <input type="hidden" name="linklogin" value="$(link-login)">
  <input type="hidden" name="linkorig" value="$(link-orig)">
  <input type="hidden" name="linkstatus" value="$(link-status)">
  <input type="hidden" name="linkloginonly" value="$(link-login-only)">
  <input type="hidden" name="chapid" value="$(chap-id)">
  <input type="hidden" name="chapchallenge" value="$(chap-challenge)">
</form>
<script>document.redirect.submit();</script>
```

The CHAP response is `MD5(chap-id + password + challenge)`, computed over bytes. RouterOS passes the id and challenge with octal escapes, which must be decoded first; see `router_bytes` in [hotspot_e2e_login.py](../scripts/hotspot_e2e_login.py).

## Why

- **mac-cookie risk.** It logs a known MAC address back in without a password. On an open network someone can copy a MAC address.
- **External portal.** Registration happens on the portal; the router only authenticates.
- **Rate limit direction.** `rate-limit` is rx/tx as seen by the router, which means guest upload/download. Swapped values are easy to miss.
- **Burst.** The profile speed is the peak and the sustained rate is a third of it. A 15/15 Mbps profile reads back from the router as `5M/5M 15M/15M 3750k/3750k 16/16`.
  - We started from the burst example in the MikroTik documentation and split the total line speed between the guests.
  - Some things need to load fast, such as opening a page. Burst gives them the full speed for a short time.
  - The router is a hAP lite. Giving every guest the full speed all the time would load it too much, so the sustained rate is a third, also for profiles with burst.
  - By calculation, after an idle period a full-speed burst lasts about 4 seconds (3750k x 16 s / 15M). This was not measured.

## How we verified it

The native captive portal prompt worked after the DNS fix, and the speed-limit test is in [02](02-dhcp-nat-firewall.md). No result of a full login run, of the CHAP retry or of the burst behaviour is recorded. The login tools are described in [08](08-testing-packet-capture.md).

## What went wrong

### "no chap for http-chap login method"

A guest left the page open for about 10 minutes. The unauthenticated host entry expired (`idle-timeout 5m`), so the CHAP challenge in the page was no longer valid. The router logged `login failed: no chap for http-chap login method` and the guest bounced back to the portal.

Fix on the portal side: keep the submitted login for 2 minutes. When the router bounces the guest, retry once with the new challenge. After a second refusal, show an error.

### A disconnected guest came straight back

Removing the active session was not enough. The saved mac-cookie logged the device in again. Remove the cookie as well. An `ip-binding` entry with `type=bypassed` also lets a device skip login.

### Known limitation: plain HTTP

There is no `dns-name` and no TLS certificate on the router, so the login page is plain HTTP.
