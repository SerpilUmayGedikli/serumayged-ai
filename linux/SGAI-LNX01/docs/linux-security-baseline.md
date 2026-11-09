# SGAI-LNX01 Linux Security Baseline

## Amaç

WSL2 Linux laboratuvarı için doğrulanabilir minimum güvenlik yaklaşımını tanımlamak; ISO 27001 uyumluluğu iddia etmemek.

## Teknik açıklama ve şirket ihtiyacı

Least privilege, ayrık kullanıcı/grup rolleri, SSH key authentication, dosya izinleri, güncelleme politikası, minimum servis, log izleme, firewall ilkeleri, backup ve secret management saldırı yüzeyini ve operasyon riskini azaltır.

## Doğrulanmış / uygulanmış kontroller

- Araçlar varsayılan olarak dry-run veya salt-okunurdur; gerçek kullanıcı, sudoers, hostname, DNS, firewall ve SSH yapılandırması değiştirilmemiştir.
- Private key içeriği okunmaz; `.gitignore` secret ve yerel artifact türlerini hariç tutar.
- Permission alıştırması yalnız `linux/SGAI-LNX01/lab-filesystem/` sınırındadır.

## Öneriler ve komutlar

```bash
bash ssh/ssh-audit.sh
bash logging/log-analysis.sh
bash scripts/health-check.sh
sudo apt update && sudo apt upgrade  # durum değiştirir; ayrı onay gerekir
```

Beklenen çıktı yalnız denetim özetidir. SSH’de remote root login kapalı ve key-only erişim dedicated sunucu için öneridir. Backup, secret vault, package patch takvimi ve audit trail manuel işletim gerektirir.

## Hatalar, çözüm ve güvenlik

Kontrolün dokümante edilmesi uygulanmış olduğu anlamına gelmez. Eksik `sshd`, firewall veya merkezi loglama bu WSL lab için bulgu değil, dedicated sunucu fazı girdisidir. Secret’ı komut satırına, loga veya Git’e yazmayın.

## WSL2 farkı

Windows host firewall ve WSL NAT bu ortamın güvenlik sınırıdır; Linux firewall/daemon davranışı dedicated server ile aynı kabul edilmez. Internet’e açık SSH, fail2ban, firewall rule’ları, disk encryption, merkezi IAM ve restore testleri VM/fiziksel sunucu için ayrı onayla yapılır.
