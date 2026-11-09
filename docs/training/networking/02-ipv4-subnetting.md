# IPv4 ve Subnetting

**Konu ve kavramlar:** IPv4 32 bittir. Subnet network, host ve broadcast alanını ayırır; şirket bunu segmentleri izole etmek için kullanır. Örnek `10.30.20.0/24`te network `.0`, gateway `.1`, broadcast `.255`tir.

**Komutlar:** PowerShell `Get-NetIPAddress`; Ubuntu `ip addr`. Bunlar adresleri gösterir, değiştirmez.

**Güvenlik ve alıştırma:** Gerçek IP’yi dokümana koymayın. IP planındaki Server VLAN için network/gateway/broadcast değerini hesaplayıp doğrulayıcıyla kontrol edin: `python3 network/tools/validate_network_plan.py`.
