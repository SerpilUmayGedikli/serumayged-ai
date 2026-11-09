# AD DNS Integration — Planned

Existing internal zone is `ad.serumayged.test`; SGAI-DC01 planned A record is `10.30.20.10`. AD requires forward/reverse A/PTR and dynamic discovery SRV records such as `_ldap._tcp.dc._msdcs.ad.serumayged.test` and `_kerberos._tcp.ad.serumayged.test`. CNAME/MX require a future named service. DNS forwarding, secure updates, zone transfer restriction and logging are planned; no DNS record is created.
