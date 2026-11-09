# Docker Temelleri

## Amaç ve şirket ihtiyacı

Docker, uygulamayı bağımlılıklarıyla paketleyen bir container platformudur. Aynı tanımla tekrarlanabilir laboratuvarlar kurmak için kullanılır.

## Teknik açıklama

Image salt-okunur şablondur; container image’ın çalışan örneğidir. Engine bunları çalıştırır, CLI komut gönderir. Container VM değildir; host kernelini paylaşır.

## Komutlar ve beklenen çıktı

PowerShell: `docker version`; Ubuntu: `docker version`. Çıktı Client ve Server sürümlerini gösterir. `docker ps -a` yalnız envanter okur.

## Risk, hata ve çözüm

`docker run`, `pull`, `build` değişiklik yapar; bu fazda kullanılmaz. “Access is denied” genellikle Docker Desktop erişim bağlamıdır; ayar değiştirmek yerine hata raporlanır.

## Güvenlik ve WSL2 farkı

Image kaynaklarını doğrulayın, secret’ı image’a koymayın. WSL2/Docker Desktop managed Engine sunar; dedicated Linux Engine’in ağ ve disk kontrolü daha doğrudandır.
