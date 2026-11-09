# Docker Compose

## Amaç ve şirket ihtiyacı

Compose, çoklu container uygulamasını sürümlü YAML ile tekrar üretilebilir tanımlar.

## Teknik açıklama

Bir Compose project; service, network, volume ve environment kapsamını bir araya getirir. SGAI gelecekte `sgai-<service>-<environment>` adı kullanır.

## Komutlar ve beklenen çıktı

PowerShell veya Ubuntu: `docker compose version`. Yalnız sürümü gösterir. `docker compose config` ancak gelecekteki yerel dosya için statik okuma amacıyla kullanılabilir.

## Risk, hata ve çözüm

`compose up/down` container ve network/volume durumunu değiştirir; Faz 02’de yasaktır. `external: true` başka projenin kaynağını bağlayabilir; kullanmayın.

## Güvenlik ve WSL2 farkı

`.env` Git dışındadır, `.env.example` sır içermez. WSL2’de bind mount yolları Windows izinleriyle farklı davranabilir; dedicated Linux’ta POSIX izinleri önceliklidir.
