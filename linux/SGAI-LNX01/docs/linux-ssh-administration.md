# Linux SSH Administration

## Amaç

SSH ile güvenli uzaktan yönetimin istemci, sunucu ve anahtar bileşenlerini öğretmek; mevcut WSL2 ortamını SSH sunucusuna dönüştürmemek.

## Teknik açıklama ve şirket ihtiyacı

`ssh` client bağlantı başlatır, `sshd` bağlantı kabul eder. Public/private key çifti parola taşıma ihtiyacını azaltır; public key sunucudaki `authorized_keys` dosyasına konur, private key asla paylaşılmaz. Bu yöntem erişim kontrolü ve olay incelemesi için önemlidir.

## Komutlar ve beklenen çıktı

```bash
bash ssh/ssh-audit.sh
ssh-keygen -t ed25519 -C "sgai-admin"
ssh-add ~/.ssh/id_ed25519
```

Audit, OpenSSH client/server varlığını, okunabiliyorsa güvenli ayarları ve yerel 22 dinlemesini gösterir; private key göstermez. Bu incelemede client mevcut, `sshd` yoktur.

## Hatalar ve çözüm

`Permission denied (publickey)` doğru public key, dosya owner/mode ve doğru kullanıcıyı kontrol etmeyi gerektirir. `Connection refused` genellikle sunucu/dinleme/firewall bulgusudur; bu fazda port açma veya sunucu kurma yapılmaz. SSH agent anahtar yüklenmemişse `ssh-add` ile yerel, kullanıcı onaylı işlem yapılır.

## Güvenlik değerlendirmesi

Dedicated Ubuntu Server için password authentication ve direct root login kapatılır; key-only erişim, sınırlı kullanıcılar, güncel paketler, firewall ve gerektiğinde Fail2ban kullanılır. `ssh/sshd_config.example` yalnız örnektir: önce `sudo sshd -t`, console recovery ve change control gerekir. Sırlar veya private key’ler Git’e/loglara konmaz.

## WSL2 ile dedicated server farkı

WSL2 Windows NAT ve host firewall arkasındadır; SSH sunucusu kurmak Windows tarafında erişim etkisi oluşturabilir. Dedicated VM/fiziksel sunucuda `sshd`, firewall, public/private ağ, host key backup ve erişim kaydı bağımsız işletilir.
