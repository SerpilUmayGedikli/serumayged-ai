# Faz 11 — Virtualization Networking

VM ağları Faz 03’ün yalnızca tasarlanmış RFC1918/VLAN modelini kullanır: yönetim VLAN 20, uygulama VLAN 30, veri VLAN 50, yedek VLAN 60. Varsayılan olarak VM ağ kartı kapalı veya host-only olmalıdır. Bridge, NAT, VLAN trunk, port yönlendirme, DHCP/DNS ve routing burada uygulanmaz.

| Akış | İlke |
|---|---|
| yönetim → VM | en az ayrıcalık, MFA/VPN tasarımı |
| web → veri | yalnızca tanımlı private portlar |
| yedek → hedef | şifreli, geri yükleme doğrulamalı |
| laboratuvar → internet | varsayılan engelli / açık onaylı |
