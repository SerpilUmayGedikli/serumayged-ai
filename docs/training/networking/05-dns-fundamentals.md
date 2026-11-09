# DNS Fundamentals

**Konu ve kavramlar:** DNS isimleri IP’ye çevirir. A/AAAA address, CNAME alias, MX mail, PTR reverse, SRV service kayıtlarıdır. Split DNS iç isimleri dış DNS’den ayırır.

**Komutlar:** PowerShell `Resolve-DnsName example.com`; Ubuntu `getent hosts example.com`. Bunlar çözümleme sorgusu üretir, DNS ayarını değiştirmez.

**Güvenlik ve alıştırma:** `ad.serumayged.test` yalnız iç tasarımdır; `.local` kullanmayın. Planın A kayıtlarını ve statik IP’lerini eşleştirin; DNS sunucusu kurmayın.
