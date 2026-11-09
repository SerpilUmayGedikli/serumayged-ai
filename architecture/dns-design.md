# DNS Design

Internal zone: `ad.serumayged.test`; `.local` is deliberately not used. SGAI-DC01 is the planned internal DNS authority at `10.30.20.10`; this is a design record, not an installed server. Forward lookup maps names to addresses; reverse lookup maps address to PTR. A/AAAA carry IPv4/IPv6, CNAME is an alias, MX mail routing, SRV service discovery. Forwarders/cache are future controlled egress; split DNS keeps internal names private.

| Record | Type | Planned value |
|---|---|---|
| sgai-dc01.ad.serumayged.test | A | 10.30.20.10 |
| sgai-lnx01.ad.serumayged.test | A | 10.30.20.11 |
| sgai-web01.ad.serumayged.test | A | 10.30.60.10 |
| sgai-db01.ad.serumayged.test | A | 10.30.50.10 |
| sgai-mon01.ad.serumayged.test | A | 10.30.20.12 |
| sgai-ai01.ad.serumayged.test | A | 10.30.20.13 |

Use restricted zone transfer, DNS logging, validation where supported, least-privilege updates and no public exposure. No DNS server or client setting is changed.
