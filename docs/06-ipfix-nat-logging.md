# 06. IPFIX NAT logging

## What

The question to answer: "who used public IP X, port P, at time T?"

```text
public IP:port + time -> NAT record -> inner IP -> HotSpot session -> guest
```

The port picks one guest out of all who share the public address. The router exports NAT events with IPFIX; a collector writes them as JSON lines.

## Where

- Router: [routeros/ipfix.rsc](../routeros/ipfix.rsc), undo with [routeros/ipfix-undo.rsc](../routeros/ipfix-undo.rsc).
- Server: a collector listening on UDP port 4739 of the tunnel address.

The code I used for this is not included, because it overlaps with work done for the company. This chapter covers the idea, the router side and the lessons.

What a collector has to do:

1. Read the **templates** the router sends. A template lists the fields of a record and their lengths.
2. Decode the **data** with the matching template. Data that arrives before its template cannot be read.
3. Watch the sequence number in each message. UDP can lose packets, and a gap shows it.
4. Write each record with the time it was received.

Useful fields in a record: `sourceIPv4Address`, `sourceTransportPort`, `postNATSourceIPv4Address`, `postNAPTSourceTransportPort`, `natEvent`, plus the export and receive times. Which fields appear depends on the router's template.

The lab collector was a time-limited measurement tool, not a log archive.

## Why

A public address is shared by many guests. Only the NAT translation, with port and time, separates them.

## How we verified it

- End to end with a simulated router.
- From the lab router: about 200 NAT records a minute and 828 records in the first hour. About 290 000 lines a day if the rate stayed constant (a projection).
- 19 unit tests on the collector.

Not done: router CPU with export on was planned, with no recorded result. The full query from "what a website sees" to a guest was planned with a real phone, with no recorded result.

## What went wrong

RouterOS 7.20 has no `comment` property on `/ip traffic-flow target` (`unknown parameter comment`). Automation must recognise its own target by address and port.

## Limits

- If the upstream modem also does NAT, the recorded "public" address is not the real one. The modem must be in bridge mode.
- Router and server clocks must be in sync by NTP.
- Destination addresses are sensitive personal data. Restrict access and log every look-up. This is not legal advice.
