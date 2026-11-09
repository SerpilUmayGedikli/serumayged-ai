# Firewall Fundamentals

**Konu ve kavramlar:** Firewall source, destination, protocol, port, direction ve action değerlendirir. Default deny yalnız iş gereksinimi olan akışı açar.

**Komutlar:** PowerShell `Get-NetTCPConnection -State Listen`; Ubuntu `ss -lntu`. Komutlar dinleyen portları gösterir; firewall kuralı eklemez.

**Güvenlik ve alıştırma:** SSH/RDP yalnız Management→Servers, PostgreSQL yalnız onaylı kaynak→Database olmalıdır. `FW-999` neden en sonda olduğunu inceleyin.
