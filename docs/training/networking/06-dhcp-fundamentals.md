# DHCP Fundamentals

**Konu ve kavramlar:** DHCP DORA (Discover, Offer, Request, Acknowledge) ile lease verir. Scope, reservation, exclusion, gateway ve DNS option kurumsal adres yönetimidir.

**Komutlar:** PowerShell `Get-NetIPConfiguration`; Ubuntu `ip route`. Mevcut lease/gateway gözlemi yapar; DHCP servisi kurmaz.

**Güvenlik ve alıştırma:** Server IP’leri DHCP havuzundan ayrılır. Guest kısa lease, Corporate daha uzun lease kullanır. `architecture/dhcp-design.md`deki bir exclusion aralığını nedenini açıklayın.
