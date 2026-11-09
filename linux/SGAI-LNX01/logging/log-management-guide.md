# Linux Logging and Troubleshooting

## Amaç

Linux olay kayıtlarını güvenle okumayı öğretir; betik hiçbir logu silmez veya değiştirmez.

## Teknik açıklama ve şirket ihtiyacı

journald systemd kayıtlarını tutar; rsyslog varsa bunları `/var/log/syslog` gibi dosyalara aktarabilir. `auth.log` authentication, kernel logları sürücü/donanım olaylarını içerir. Log rotation disk taşmasını önler; olay analizi ve audit trail için gereklidir.

## Komutlar ve beklenen çıktı

```bash
bash logging/log-analysis.sh
bash logging/log-analysis.sh '1 hour ago'
journalctl -p warning..alert --no-pager
```

Çıktı erişilebilir kaynaklardan son warning/error satırları ve sınırlama özeti içerir.

## Hatalar, çözüm ve güvenlik

Permission denied normal olabilir; gereksiz sudo kullanmayın. Log yoksa systemd/rsyslog farklı olabilir. Sırlar, token’lar ve kişisel veriler loglara yazılmamalı; erişim ve retention sınırlandırılmalıdır.

## WSL2 farkı

WSL lifecycle’i ve Windows entegrasyonu log kalıcılığını etkileyebilir. VM/fiziksel sunucuda disk doluluğu, merkezi loglama ve rotation daha kritik işletim kontrolleridir.
