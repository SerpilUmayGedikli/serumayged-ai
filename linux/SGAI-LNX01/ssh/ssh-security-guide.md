# SSH Administration and Security

## Amaç

SSH istemcisi uzak bağlantı başlatır; `sshd` sunucusu bağlantı kabul eder. Audit betiği yalnızca varlığı, uygun yapılandırma satırlarını ve yerel dinlemeyi inceler.

## Teknik açıklama ve şirket ihtiyacı

Public key authentication’da private key kullanıcıda kalır, public key sunucudaki `~/.ssh/authorized_keys` dosyasındadır. SSH agent private key’i kısa süreli bellekte tutabilir. Bu yapı, parola saldırısı riskini azaltır ve denetlenebilir uzaktan yönetim sağlar.

## Komutlar ve beklenen çıktı

```bash
bash ssh/ssh-audit.sh
ssh-keygen -t ed25519 -C "sgai-admin"  # private key’i güvenli saklayın
ssh -o PreferredAuthentications=publickey user@server
```

Audit, istemci/sunucu durumu ve yalnızca güvenli yapılandırma özetini verir. `sshd_config.example` özel bir Ubuntu Server içindir; WSL2’ye uygulanmaz.

## Hatalar, çözüm ve güvenlik

“Connection refused” sunucu çalışmıyor veya firewall engelliyor olabilir; port açmayın. Parola authentication brute force, root login ayrıcalık yükseltme riski taşır. Fail2ban gerçek internet’e açık sunucuda tekrar eden başarısız girişleri sınırlama kavramıdır; WSL2 laboratuvarına kurulmaz.

## WSL2 farkı

WSL2 NAT/Windows port yönlendirmesi kullanabilir; yanlışlıkla dış erişim oluşabilir. Dedicated Ubuntu Server’da firewall, `sshd`, güncellemeler ve console recovery ayrı planlanır. Fiziksel sunucuda ayrıca donanım erişimi korunur.
