# Linux Services and systemd

## Amaç

`service-status.sh`, SGAI-LNX01’de systemd ve birim durumunu değiştirmeden inceler.

## Teknik açıklama ve şirket ihtiyacı

systemd, PID 1 olarak çalışan servis yöneticisidir. `systemctl` unit (service, timer, target) yaşam döngüsünü; `journalctl` kayıtlarını yönetir. Kurumsal ortamda bağımlılıklar, restart politikaları ve görünür kayıtlar kontrollü işletim sağlar.

## Komutlar ve beklenen çıktı

```bash
bash services/service-status.sh
systemctl status ssh       # salt-okunur
journalctl -u ssh --no-pager
```

Çıktı PID 1, WSL2 ve systemctl durumunu gösterir. `systemctl start|stop|enable|restart NAME` sistem durumunu değiştirir; bu fazda çalıştırmayın.

## Hatalar, çözüm ve güvenlik

“System has not been booted with systemd” WSL2’de systemd kapalı olduğunda normaldir; etkinleştirmeyin. Unit bulunamazsa paket/servis yoktur. Minimum servis, least privilege, kayıt inceleme ve kontrollü restart kullanın.

## WSL2 farkı

Bu WSL örneğinde systemd aktif olsa da Windows kapatıldığında ortam durabilir. Ubuntu Server VM’de boot target, daemon kalıcılığı ve ağ servisleri daha bağımsız yönetilir; fiziksel sunucuda donanım/firmware sorumluluğu da eklenir.
