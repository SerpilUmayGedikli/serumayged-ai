# Container Güvenliği

## Amaç ve şirket ihtiyacı

Container’ların saldırı yüzeyini azaltmak için temel kontrolleri açıklar.

## Teknik açıklama

Non-root user, minimal image, pinned version/digest, read-only root filesystem, capability azaltma, secret ayrımı ve healthcheck güvenli tasarımın parçalarıdır.

## Komutlar ve beklenen çıktı

PowerShell/Ubuntu: `docker image ls` envanter verir. Image tarama veya image indirme bu fazın kapsamı dışındadır.

## Risk, hata ve çözüm

Docker socket erişimi root-eşdeğeri güç verebilir. TCP 2375 şifresiz daemon erişimidir ve açılmayacaktır. Private key, parola ve token image layer, Compose YAML veya loglara yazılmaz.

## Güvenlik ve WSL2 farkı

Container izolasyonu tam VM güvenlik sınırı değildir. WSL2/Windows host ayrı tehdit yüzeyi taşır; production server’da registry policy, runtime policy ve merkezi loglama eklenir.
