# Docker Troubleshooting

## Amaç ve şirket ihtiyacı

Docker sorunlarını değişiklik yapmadan teşhis etmeyi öğretir.

## Teknik açıklama

Önce CLI, context ve Engine erişimi; sonra salt-okunur container/image/network/volume envanteri ve anlık kaynak kullanımı incelenir.

## Komutlar ve beklenen çıktı

PowerShell: `pwsh -File .\docker\inventory\docker-health-check.ps1`; Ubuntu: `bash docker/inventory/docker-health-check.sh`. Çıktı context ve Engine erişim durumudur.

## Risk, hata ve çözüm

“Access denied” veya “connection refused” çıktısında konteyneri yeniden başlatmayın, socket/TCP 2375 açmayın ve Docker Desktop ayarını değiştirmeyin. Bulgu ve zaman damgasını raporlayın. Dış `fitlog` ortamındaki restarting Vector olayı bu fazda sadece gözlemdir.

## Güvenlik ve WSL2 farkı

Sorun giderme log/secret sızıntısı yapmamalıdır. WSL2 ve Desktop hata kaynakları Windows, named pipe, Linux VM veya Compose projesi olabilir; dedicated Linux’ta Unix socket ve systemd daha doğrudan incelenir.
