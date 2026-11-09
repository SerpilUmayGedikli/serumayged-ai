# Docker Desktop ve WSL2

## Amaç ve şirket ihtiyacı

Windows geliştirme deneyimini Linux container çalışma zamanı ile güvenli biçimde ilişkilendirir.

## Teknik açıklama

Docker Desktop Engine’i yönetir; WSL2 Ubuntu CLI istemcisi olabilir. `docker context show` hangi Engine’e komut gittiğini gösterir. SGAI için tek Engine `desktop-linux`tır.

## Komutlar ve beklenen çıktı

PowerShell: `docker context show`; Ubuntu: `docker context show`. Beklenen context `desktop-linux`tır. `docker compose version` Compose eklentisini doğrular.

## Risk, hata ve çözüm

WSL içine ikinci Engine kurmak socket/daemon çakışması yaratabilir. Erişim hatasında daemon TCP/2375 açmayın veya Desktop ayarlarını değiştirmeyin.

## Güvenlik ve WSL2 farkı

Windows host firewall, WSL NAT ve Desktop kaynak sınırları etkilidir. Dedicated Ubuntu Server’da daemon, socket izni ve firewall işletim ekibinin sorumluluğundadır.
