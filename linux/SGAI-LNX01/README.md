# SGAI-LNX01 — Linux Infrastructure Server

Bu dizin, WSL2 Ubuntu üzerinde güvenli Linux yönetimi alıştırmaları içerir. `SGAI-LNX01` mantıksal bir sunucu kimliğidir; gerçek Windows veya WSL hostname’i değiştirilmez, şirket domain’i yapılandırılmaz ve hiçbir servis internet’e açılmaz.

Başlangıç: `bash inventory/system-inventory.sh`, `bash scripts/health-check.sh` ve `bash ssh/ssh-audit.sh`. Kullanıcı/grup araçları varsayılan olarak dry-run’dır. `permissions-lab.sh` yalnızca bu dizindeki `lab-filesystem/` altında değişiklik yapar.

**Linux Administration Toolkit (Faz 21.21, `TESTED_WITH_FIXTURES`):** `scripts/` altında salt okunur, parametreli ve JSON çıktılı araçlar vardır: `server_health.sh`, `user_audit.sh`, `service_monitor.sh`, `disk_alert.sh`, `log_analyzer.sh`, `security_audit.sh`, `ssl_checker.sh`, `backup.sh` (varsayılan dry-run) ve `service_recovery.sh` (yalnızca plan). Hepsini `bash scripts/sgai-admin.sh` tek bir sağlık özetinde birleştirir. Ortak kütüphane `scripts/common.sh` dosyasıdır. Mimari, kullanım, güvenlik, sorun giderme ve test kanıtı: [docs/linux-admin-toolkit.md](docs/linux-admin-toolkit.md). Araçlar gerçek bir sunucuda veya WSL'de çalıştırılmadı; yalnızca fixture'larla test edildi.

WSL2 bir geliştirme ortamıdır: Windows ağı ve yaşam döngüsü ile bütünleşir, sanal donanım kaynakları dinamiktir ve üretim sunucusu izolasyonu sağlamaz. Ayrı Ubuntu Server VM veya fiziksel sunucu; bağımsız boot, ağ, firewall, depolama ve bakım sınırları sunar.
