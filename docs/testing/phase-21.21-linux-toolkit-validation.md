# Faz 21.21 - SGAI-LNX01 Linux Administration Toolkit Doğrulaması

**Tarih:** 2026-11-17 · **Ortam:** Windows 11 Home, Git for Windows bash 5.2 (MSYS), Python 3.12, OpenSSL 3.2.3
**Sonuç:** araçlar `TESTED_WITH_FIXTURES`; gerçek Linux/WSL üzerinde `NOT_RUN`; hiçbir şey `DEPLOYED` değil.

> Sınırlar: WSL, Ubuntu dağıtımı, Docker Desktop/Engine başlatılmadı; paket kurulmadı; kullanıcı, grup, servis, SSH, firewall, izin veya disk ayarı değiştirilmedi; ağ bağlantısı kurulmadı; Supabase/fitlog kaynaklarına dokunulmadı; commit, stage veya push yapılmadı.

## Başlangıç durumu

HEAD `f6e85a6`, dal `master`, 17 commit, remote yok, staged dosya yok, çalışma ağacı temiz. Görev metninde beklenen "HEAD `49d422f`, 14 commit, 8 modified + 3 untracked" durumu, önceki commit checkpoint'i (`fa249fe`, `73f9220`, `f6e85a6`) nedeniyle artık geçerli değildi; gerçek durum esas alındı. Not: o checkpoint görevi de "21.19" numarasını taşıyordu.

## İnceleme ve kapsam kararları

- Faz 01 dosyaları (`linux/SGAI-LNX01/`) incelendi: `scripts/common.sh` (16 satır), `health-check.sh`, `system-summary.sh`, `inventory/*`, `services/service-status.sh`, `ssh/ssh-audit.sh`, `logging/log-analysis.sh`, `users/*`, `tests/test-*.sh`.
- `common.sh` genişletildi; Faz 01 fonksiyonları değişmedi. Yeni araçlar mevcut `scripts/` dizinine eklendi, yeni dizin açılmadı.
- Faz 01 betikleri değiştirilmedi. Yeni araçlarla örtüşen dört betik (`health-check.sh`, `service-status.sh`, `ssh-audit.sh`, `log-analysis.sh`) belgelerde ve Faz 01 testlerinde kullanılıyor. Birleştirme ayrı bir karar konusudur.
- Depoya `.gitattributes` eklendi (`*.sh text eol=lf`). `core.autocrlf=true` olan bir Windows klonunda `.sh` dosyaları CRLF ile açılır ve bash bunları çalıştıramaz; kural bunu önler.

## Çalıştırılan kontroller

| Kontrol | Sonuç |
|---|---|
| `bash -n` (`linux/SGAI-LNX01` altındaki tüm `.sh` dosyaları, Faz 01 dahil) | PASS |
| ShellCheck | NOT_RUN (kurulu değil; kurulmadı) |
| `tests/phase_21/test_linux_toolkit.py` | PASS, 210 kontrol |
| Mevcut 19 test dosyası + yeni test (toplam 20) | PASS |
| 6 doğrulayıcı | VALID |
| JSON sözdizimi, Markdown bağlantıları, `git diff --check` | PASS (yeni belgelere giden bağlantılar dosyalar commit edilene kadar "takipsiz" görünür) |
| Secret / kişisel yol taraması | 0 bulgu (testteki sahte token'lar çalışma anında birleştiriliyor) |

## Fixture test kapsamı (test_linux_toolkit.py)

| Alan | Senaryolar |
|---|---|
| Ortak | LF satır sonları, `--help`/`--version`, bilinmeyen seçenek -> 64, yasak komut taraması (rm, mkfs, dd, fdisk, parted, chmod, chown, user*/group*, iptables, nft, apt, curl, wget, durum değiştiren systemctl), JSON kaçışı, maskeleme, eksik bağımlılık -> 69, root algılama |
| server_health | OK / bellek WARNING / bellek CRITICAL / disk %96 CRITICAL; `/proc` yok -> 3; tmpfs atlanır; boşluklu mount noktası; host adı gizli; eşik doğrulama |
| user_audit | UID 0 ikinci hesap -> CRITICAL; boş ve geçersiz shell; sistem/normal ayrımı; sudo üyeleri; shadow ve GECOS yazdırılmaz; `--output` yalnızca istenince ve üzerine yazmadan; passwd yok -> 66 |
| service_monitor | active -> 0, inactive -> 1, failed/not-found -> 2, systemd yok -> 3, birim yok / güvensiz ad -> 64; yalnızca `systemctl show` çağrıldı |
| disk_alert | %50/%85/%95 -> 0/1/2; birden çok yol; boşluklu yol; hatalı eşikler -> 64; yol yok -> 66; gerçek `df` ile salt okunur çalıştırma |
| log_analyzer | seviye sayımı (WARN+WARNING), en sık mesaj, servis bazında hata, maskeleme (parola, ghp token, Bearer), tarih aralığı filtresi, boş dosya -> 0, dosya yok / dizin -> 66, hatalı `--since`/`--top` -> 64, sahte journalctl ile `--journal --unit`, journalctl yok -> 69 |
| security_audit | PermitRootLogin yes -> CRITICAL; Include içindeki ilk değer kazanır; Match bloğunda durma; NOPASSWD -> WARNING; sudo üyeleri; sahte `stat` ile izin kontrolleri (666 passwd, 644 shadow); sertleştirilmiş fixture -> OK; world-writable yalnızca plan; sınırlı tarama |
| ssl_checker | test sırasında üretilen sertifikalar: geçerli (PEM ve DER) -> OK, 20 gün -> WARNING, 3 gün / süresi dolmuş / henüz geçerli değil -> CRITICAL; anahtar dosyası ve eksik dosya -> 66; hatalı `--remote` ve port -> 64; yerel modda `s_client` çağrısı yok |
| backup | dry-run hiçbir şey yazmaz (3 dosya, 8 hassas öğe hariç); `--apply` arşiv + `.sha256` + doğrulama; arşiv yalnızca planlanan dosyaları içerir; kaynak değişmez; `--verify` OK ve kesik arşiv -> 2; hedef yok, hedef kaynak içinde, depo, fitlog yolu, `/etc` için izin yok -> reddedilir |
| service_recovery | `--failed` dry-run plan; `executed_commands: []`; yeniden başlatma yalnızca "NOT executed" önerisi; yalnızca `show`/`list-units`; başarısız birim yok -> 0; systemd yok -> 3 |
| sgai-admin | tüm bileşenler OK -> 0; servis belirtilmezse SKIPPED; en kötü bileşen kazanır (CRITICAL -> 2); systemd yok -> UNKNOWN (3); host adı yok; eşik ve birim adı doğrulama |

## NOT_RUN ve sınırlamalar

- Gerçek Ubuntu 24.04 / WSL2 üzerinde çalıştırma: çalıştırılmadı (WSL başlatma yasak). Testler Git Bash üzerinde fixture'larla koştu. GNU araç davranışı (`df -PT`, `find -printf`, `date -d`, `stat -c`, `sed ...I`) Ubuntu ile aynı ailedendir, ancak bu doğrulanmış sayılmaz.
- Gerçek systemd/journald, gerçek `/etc/ssh/sshd_config`, gerçek sudoers: NOT_RUN.
- `ssl_checker.sh --remote`: tasarım gereği NOT_RUN (ağ bağlantısı yok).
- World-writable tespiti: Windows'ta (NTFS) POSIX izin bitleri olmadığı için yalnızca taramanın çalıştığı doğrulandı; Linux'ta test tespit de doğrular.
- Faz 01 kabuk testleri (`linux/SGAI-LNX01/tests/test-*.sh`): yalnızca `bash -n` ile kontrol edildi. `test-health-check.sh` bir DNS sorgusu yapabilir, `test-permissions.sh` depo içindeki lab dosyalarının izinlerini değiştirir; bu yüzden çalıştırılmadı.
- Dosya izinleri: on araç Faz 21.22 commit'inde `100755` olarak kaydedildi; `common.sh` (source edilen kütüphane) ve Faz 01 betikleri `100644` kalır.
- Commit sonrası temiz bir Windows klonunda `.gitattributes` etkisinin doğrulanması: commit yapılmadığı için NOT_RUN.
