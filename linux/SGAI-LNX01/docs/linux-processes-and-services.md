# Linux Processes and Services

## Amaç

Process, service ve systemd ilişkisini güvenli gözlemle öğretir.

## Teknik açıklama ve şirket ihtiyacı

Process çalışan programdır; service uzun ömürlü process yönetimidir. Unit dependency, restart policy ve target’lar düzenli işletim sağlar. Şirketler hizmet kesintisini azaltmak ve olay kök nedenini bulmak için bunları izler.

## Komutlar ve beklenen çıktı

```bash
ps -ef | head
bash services/service-status.sh
systemctl list-units --type=service --state=running  # salt-okunur
```

İlk iki komut süreç ve ortam durumunu gösterir. `kill`, `systemctl restart` veya `systemctl enable` durum değiştirir; bu fazda kullanılmaz.

## Hatalar, çözüm ve güvenlik

Bir servisi rastgele öldürmek veri kaybı yaratabilir. Önce `systemctl status`, `journalctl -u NAME` ve kaynak kullanımını inceleyin. Servisi minimum yetki, ayrı servis hesabı ve denetimli restart ile çalıştırın.

## WSL2 farkı

WSL2 process’leri Windows kaynak politikalarına tabidir. Ubuntu Server VM ve fiziksel sunucuda boot sonrası daemon, network service ve resource limitleri daha öngörülebilir biçimde işletilir.
