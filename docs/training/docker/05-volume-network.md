# Docker Volume ve Network

## Amaç ve şirket ihtiyacı

Kalıcı veri ve servis iletişim sınırlarını planlı yönetmeyi öğretir.

## Teknik açıklama

Volume container’dan bağımsız veri tutar; network container DNS/iletişimini sınırlar. SGAI standardı `sgai_<service>_data` ve `sgai_<service>_net`tir.

## Komutlar ve beklenen çıktı

PowerShell: `docker volume ls`, `docker network ls`; Ubuntu: aynı komutlar. Listeleme mevcut kaynakları değiştirmez.

## Risk, hata ve çözüm

`volume prune`, `network rm` veya ortak volume bağlamak veri kaybı/çakışma riski taşır. fitlog veya başka dış proje kaynaklarına dokunmayın.

## Güvenlik ve WSL2 farkı

Private network, minimum port ve ayrı volume kullanın. Desktop mount yolu Windows tarafında yaşar; production Linux’ta mountpoint, şifreleme ve backup politikası ayrı yönetilir.
