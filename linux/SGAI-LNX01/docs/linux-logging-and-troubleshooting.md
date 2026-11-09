# Linux Logging and Troubleshooting

## Amaç

Bir sorun için güvenli, tekrar edilebilir teşhis sırası sağlamaktır.

## Teknik açıklama ve şirket ihtiyacı

Önce semptom, sonra kaynak, service status ve log kanıtı toplanır. journald, rsyslog, authentication ve kernel kayıtları birlikte değerlendirilir. Bu yaklaşım MTTR’ı düşürür ve audit trail üretir.

## Komutlar ve beklenen çıktı

```bash
bash logging/log-analysis.sh
df -h /
free -h
journalctl -p warning..alert --no-pager
```

Çıktı, log erişim durumunu, son uyarıları ve kapasite göstergelerini verir.

## Hatalar, çözüm ve güvenlik

Log eksikliği hata kanıtı değildir; retention veya yetki sebep olabilir. Gizli bilgileri ticket veya Git’e kopyalamayın. Önce salt-okunur kontroller kullanın, değişiklik gerekiyorsa onay ve geri dönüş planı oluşturun.

## WSL2 farkı

WSL durduğunda servis/oturum günlükleri VM’deki kadar sürekli olmayabilir. Dedicated sistemlerde merkezi log toplama, disk alarmı ve saat senkronizasyonu ayrıca tasarlanır.
