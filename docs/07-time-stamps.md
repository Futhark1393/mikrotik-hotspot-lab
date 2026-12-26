# 07. Time stamps (RFC 3161)

## What

A test of the time-stamp service of Kamu SM, the Turkish state certification centre. Only the hash of a file is sent, and a signed `.tsr` comes back. All work was done with a **test** account.

The service needs its own `identity` HTTP header. It is a hex-encoded DER structure: account id, salt, iteration count, IV and the file digest (for the balance query: a hash of account id and time) encrypted with a key derived from the password.

## Where

The code I used for this is not included, because it overlaps with work done for the company. This chapter covers the idea, the request format and the lessons.

The request that worked used SHA-256 without parameters, a random 160-bit nonce and the policy value of the vendor client.

To verify a stamp:

```bash
openssl ts -verify -data <FILE> -in <FILE>.tsr -CAfile <ROOT.pem> -untrusted <CHAIN.pem>
```

## Why

A time stamp from a trusted third party shows that a file with this hash existed at that time.

## How we verified it

After matching the vendor client's request, the service answered "granted", and the digest and nonce matched. `openssl ts -verify` with the correct test root printed `Verification: OK`. The client also had 22 offline unit tests.

Not done: live account and live roots.

## What went wrong

### Every request rejected

Our first requests followed the format of an unofficial open-source client. All were rejected (failInfo 3,4) in every variant: SHA-512/256, certReq, hash parameters NULL or absent, random or time nonce. The balance query worked, and rejections cost no credit.

The vendor's official console client (Zamane) got a stamp with the same account. So the account was fine and our request was the difference. We pointed that client at a local listener on `127.0.0.1` (nothing went to the internet, no credit was used) and compared the two requests.

Differences: `reqPolicy 2.16.792.1.2.1.1.5.7.3.1`, a 160-bit nonce, SHA-256 without parameters, and an identity header with an 8-byte salt and a separate 16-byte IV.

### Verification failed against the old root

`openssl ts -verify` first failed against the older test root (T6), because the TSA certificate now chains to "TEST NES6 EC384 S2". With that root it passed.

Lesson: do not pin the TSA certificate. Take it from the stamp and verify it up to the trusted root.
