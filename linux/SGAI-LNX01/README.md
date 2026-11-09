# SGAI-LNX01 — Linux Infrastructure Server

Bu dizin, WSL2 Ubuntu üzerinde güvenli Linux yönetimi alıştırmaları içerir. `SGAI-LNX01` mantıksal bir sunucu kimliğidir; gerçek Windows veya WSL hostname’i değiştirilmez, şirket domain’i yapılandırılmaz ve hiçbir servis internet’e açılmaz.

Başlangıç: `bash inventory/system-inventory.sh`, `bash scripts/health-check.sh` ve `bash ssh/ssh-audit.sh`. Kullanıcı/grup araçları varsayılan olarak dry-run’dır. `permissions-lab.sh` yalnızca bu dizindeki `lab-filesystem/` altında değişiklik yapar.

WSL2 bir geliştirme ortamıdır: Windows ağı ve yaşam döngüsü ile bütünleşir, sanal donanım kaynakları dinamiktir ve üretim sunucusu izolasyonu sağlamaz. Ayrı Ubuntu Server VM veya fiziksel sunucu; bağımsız boot, ağ, firewall, depolama ve bakım sınırları sunar.
