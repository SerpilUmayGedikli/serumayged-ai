# Docker Kaynak Yönetimi

## Amaç ve şirket ihtiyacı

16 GB Windows host, yaklaşık 7.6 GiB Docker Engine belleği ve 4 GB VRAM sınırında stabil geliştirme sağlar.

## Teknik açıklama

CPU/RAM limitleri gelecekte service düzeyinde belirlenecek tahminlerdir. `docker stats --no-stream` anlık gözlemdir; kapasite garantisi değildir.

## Komutlar ve beklenen çıktı

PowerShell/Ubuntu: `docker stats --no-stream`. Çıktı mevcut container CPU, memory ve I/O kullanımını gösterir.

## Risk, hata ve çözüm

Monitoring, database, AI training, model serving ve k3s aynı anda çalıştırılmaz. GPU erişimi yoksa CPU fallback veya daha küçük model gerekir; VRAM taşmasında servis başlatma değil profil planı gözden geçirilir.

## Güvenlik ve WSL2 farkı

Host stabilitesi önceliktir. Docker Desktop kaynakları WSL2 içinde dinamik görünebilir; dedicated server’da cgroup limitleri ve host rezervi daha doğrudan izlenir.
