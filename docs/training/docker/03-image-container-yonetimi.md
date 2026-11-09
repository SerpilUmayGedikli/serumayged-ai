# Image ve Container Yönetimi

## Amaç ve şirket ihtiyacı

Image envanteri, container lifecycle ve sürüm riskini anlamayı sağlar.

## Teknik açıklama

Lifecycle create/start/stop/remove adımlarından oluşur. `docker image ls` image’ları, `docker ps -a` container durumlarını listeler. Tag değişebilir; digest daha kesin kimliktir.

## Komutlar ve beklenen çıktı

PowerShell: `docker ps -a --format '{{json .}}'`; Ubuntu: aynı komut. Çıktı sadece ad, durum ve image bilgisidir.

## Risk, hata ve çözüm

`docker rm`, `rmi`, `restart`, `start`, `stop`, `pull` durum değiştirir; kullanmayın. Restarting container gözlemi, otomatik çözümleme yetkisi değildir.

## Güvenlik ve WSL2 farkı

Minimal, imzalı/denetlenmiş ve pinlenmiş image kullanın. Desktop’ta diğer projelerin image/container kaynakları ortak Engine’de görünür ama sahipliği farklıdır.
