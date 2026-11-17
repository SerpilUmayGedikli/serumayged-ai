# SGAI-LNX01 Linux Administration Toolkit (Faz 21.21)

Durum: **TESTED_WITH_FIXTURES**. Araçlar yazıldı (`IMPLEMENTED`), statik olarak doğrulandı (`STATICALLY_VALIDATED`) ve yalnızca sahte girdilerle (fixture) test edildi. Gerçek bir Linux sunucusunda veya WSL Ubuntu'da çalıştırılmadı: `RUNTIME_VERIFIED` değil, `DEPLOYED` hiç değil.

## A. Mimari

**SGAI-LNX01'in yeri.** SGAI-LNX01, SERUMAYGED AI mimarisindeki 11 mantıksal sunucudan biridir (`ad.serumayged.test`, `10.30.0.0/16`). Linux yönetimini ve iki mantıksal rolü (SGAI-SEC01, SGAI-AUTO01) taşır. Ayrı bir VM veya fiziksel makine değildir; bugünkü karşılığı Windows 11 Home üzerindeki WSL2 Ubuntu 24.04.3 ortamıdır. WSL2 bir geliştirme ortamıdır: kaynakları dinamik, yaşam döngüsü Windows'a bağlı ve üretim izolasyonu sağlamaz. Bu yüzden araçlar "SGAI-LNX01" adıyla rapor verir ama gerçek host adını varsayılan olarak yazmaz.

**Girdi ve çıktı akışı.**

```
/proc, /etc/os-release, df ─────────► server_health.sh ─┐
df ─────────────────────────────────► disk_alert.sh ────┤
systemctl show ─────────────────────► service_monitor.sh┼──► sgai-admin.sh ──► metin özet / tek JSON
sshd_config(+Include), stat, sudoers ► security_audit.sh┘
/etc/passwd, /etc/group, /etc/shells ► user_audit.sh        (ekrana; dosyaya yalnızca --output ile)
log dosyası veya journalctl ────────► log_analyzer.sh      (maskelenmiş özet)
PEM/DER sertifika (--remote ayrıca) ► ssl_checker.sh
açıkça verilen dizinler ────────────► backup.sh            (dry-run; --apply ile tar.gz + .sha256)
systemctl show / list-units --failed► service_recovery.sh  (yalnızca plan)
```

**Ortak Bash kütüphanesi.** Tüm araçlar `scripts/common.sh` dosyasını kullanır. Faz 01 fonksiyonları (`log`, `info`, `warn`, `die`, `has_command`, `json_escape`, `is_wsl` vb.) değiştirilmeden korundu. Faz 21.21 `sgai_*` fonksiyonlarını ekledi:

| Fonksiyon | Görev |
|---|---|
| `sgai_log`, `sgai_info`, `sgai_warning`, `sgai_error` | `2026-11-17T15:30:00+0300 [WARNING] araç: mesaj` biçiminde stderr kaydı |
| `sgai_die`, `sgai_usage_error` | standart çıkış koduyla durma |
| `sgai_require_cmd` | eksik komutları adlandırıp 69 ile çıkma |
| `sgai_need_value`, `sgai_require_percent`, `sgai_is_uint`, `sgai_valid_unit` | parametre doğrulama |
| `sgai_is_root` | root gerektiren ve gerektirmeyen kontrolleri ayırma |
| `sgai_json_str`, `sgai_json_num`, `sgai_json_bool` | geçerli JSON üretimi (kaçış ve kontrol karakterleri) |
| `sgai_mask_secrets` | parola, token, API anahtarı, Bearer, AKIA, `ghp_`, JWT ve özel anahtar satırlarını maskeleme |
| `sgai_systemd_available` | `systemctl` var mı ve sistem systemd ile mi açıldı (`/run/systemd/system`) |
| `sgai_group_members`, `sgai_path_inside`, `sgai_write_output` | grup üyeleri, yol karşılaştırma, üzerine yazmayan rapor dosyası |

Depo kökü ve araç dizini `common.sh` konumundan bulunur; çalışma dizininden bağımsızdır.

**Çıkış kodu standardı.**

| Kod | Anlam |
|---|---|
| 0 | OK |
| 1 | WARNING |
| 2 | CRITICAL |
| 3 | UNKNOWN (örneğin systemd yok, `/proc` okunamıyor) |
| 64 | hatalı seçenek veya değer |
| 66 | girdi dosyası/dizini yok veya okunamıyor |
| 69 | gerekli komut yok |
| 73 | çıktı yazılamadı veya güvenlik nedeniyle reddedildi |

**Faz 01 araçlarıyla ilişki.** Faz 01'in `health-check.sh`, `services/service-status.sh`, `ssh/ssh-audit.sh` ve `logging/log-analysis.sh` betikleri değiştirilmedi; mevcut belgeler ve `tests/test-*.sh` onlara dayanıyor. Yeni araçlar aynı alanları daha ayrıntılı, parametreli ve JSON çıktılı kapsıyor. Eski betiklerin yeni araçlara yönlendirilmesi veya kaldırılması ayrı bir karar konusudur (davranış değişikliği olduğu için bu fazda yapılmadı).

## B. Kurulum ve kullanım

Hedef ortam: Ubuntu 24.04 (WSL2 veya ayrı VM), GNU bash 5, GNU coreutils/findutils/sed/awk, `tar`, `gzip`, `sha256sum`. İsteğe bağlı: `systemctl`, `journalctl` (systemd), `openssl` (sertifikalar). Kurulum gerekmez. On araç depoda yürütülebilir (`100755`) olarak kayıtlıdır; örnekler her ortamda aynı çalışsın diye `bash` ile çağırır. `common.sh` yalnızca `source` edilen bir kütüphanedir ve `100644` kalır:

```bash
cd linux/SGAI-LNX01
bash scripts/server_health.sh            # metin rapor
bash scripts/server_health.sh --json     # tek JSON nesnesi
bash scripts/user_audit.sh
bash scripts/service_monitor.sh ssh cron
bash scripts/disk_alert.sh --path /var --warning 75 --critical 90
bash scripts/log_analyzer.sh --file ./ornek.log --since "2026-11-17 08:00"
bash scripts/log_analyzer.sh --journal --unit ssh
bash scripts/security_audit.sh
bash scripts/ssl_checker.sh --file ./sertifika.pem
bash scripts/backup.sh --source ./belgeler --dest /mnt/yedek            # dry-run
bash scripts/service_recovery.sh --failed
bash scripts/sgai-admin.sh --service ssh --json
```

Her araç `--help` ve `--version` destekler. `user_audit.sh` sonucu dosyaya yalnızca `--output DOSYA` ile yazar (dosya önceden var olmamalı, izin 600).

## C. Güvenlik

- **Varsayılan salt okunur.** Hiçbir araç paket kurmaz, servis başlatmaz/durdurmaz, kullanıcı veya grup değiştirmez, izin değiştirmez, firewall veya ağ ayarına dokunmaz, disk temizlemez. Testler betiklerde `rm`, `mkfs`, `dd`, `fdisk`, `parted`, `chmod`, `chown`, `useradd/usermod/userdel`, `iptables`, `nft`, `apt`, `curl`, `wget` ve durum değiştiren `systemctl` alt komutlarının çalıştırılmadığını denetler.
- **Root gereksinimi.** Hiçbir araç root gerektirmez. Root olmadan okunamayan dosyalar (örneğin `sudoers`) atlanır ve bu durum `INFO` olarak bildirilir.
- **Hassas veri.** Parola hash veritabanı içerik olarak hiç okunmaz; `security_audit.sh` yalnızca `stat` ile izinlerine bakar. GECOS (gerçek ad) yazdırılmaz. Host adı varsayılan olarak gizlidir (`--show-hostname` ile açılır). Log çıktısındaki parola/token benzeri değerler maskelenir.
- **Dry-run.** `backup.sh` `--apply` olmadan hiçbir şey yazmaz; `service_recovery.sh` yalnızca plan yazdırır.
- **Yedekleme sınırları.** Kritik dizinler (`/`, `/etc`, `/home` vb.) için aynı yolla `--allow-critical` gerekir. Depo, `fitlog` veya `supabase` içeren yollar reddedilir. Hedef otomatik oluşturulmaz. Mevcut dosyanın üzerine yazılmaz ve hiçbir dosya silinmez. `.env*`, anahtar ve sertifika dosyaları, SSH özel anahtarları, `credentials*`, `*secret*`, `*token*` ile `.ssh`, `.gnupg`, `.aws`, `.kube` ve `.docker` dizinleri her zaman dışarıda kalır. Bu araç SGAI-BKP01 tasarımının (Restic adayı) yerine geçmez.
- **Ağ.** Yalnızca `ssl_checker.sh --remote` bağlantı kurar ve bu açık bir seçenektir; bu fazda hiç çalıştırılmadı.
- **Kapsam dışı.** Otomatik hardening, servis kurtarma otomasyonu ve kullanıcı yönetimi değişiklikleri sonraki, allowlist'li ve ayrıca onaylanmış bir fazın konusudur.

## D. Sorun giderme

| Belirti | Neden ve çözüm |
|---|---|
| `required command(s) not found: ...` (69) | Komut kurulu değil. Paketi araç kurmaz; yöneticinin onayıyla kurulmalı. `journalctl` yoksa `--file` kullanın |
| `cannot read ...` / `not readable` | Yetki yetersiz veya dosya yok. Root gerektirmeyen sonuçlar yine verilir; `sudoers` kontrolü `INFO` ile atlanır |
| `systemd is not available` (3) | WSL'de systemd kapalı olabilir veya sistem systemd ile açılmamıştır. Araç servisleri değerlendirmez; systemd'yi araç etkinleştirmez |
| `log file not found` / `not a readable regular file` (66) | Yol yanlış, dizin verilmiş veya okuma izni yok |
| `unknown option` / `must be ...` (64) | Hatalı parametre; `--help` çıktısına bakın. Eşiklerde warning < critical olmalı |
| JSON ayrıştırılamıyor | stdout'a yalnızca JSON yazılır; günlük satırları stderr'dedir. `2>/dev/null` veya `SGAI_QUIET=1` kullanın |
| `$'\r': command not found` | Betik CRLF satır sonuyla açılmış. Depoda `.gitattributes` `*.sh` için LF zorunlu kılar; dosyayı yeniden checkout edin |

## E. Test kanıtı

Ayrıntılı kayıt: [phase-21.21-linux-toolkit-validation.md](../../../docs/testing/phase-21.21-linux-toolkit-validation.md).

- `tests/phase_21/test_linux_toolkit.py`: 210 kontrol. Sözdizimi, LF satır sonları, `--help`/`--version`, hatalı seçenekler, yasak komutlar, JSON ve maskeleme, her aracın fixture senaryoları, negatif durumlar ve `sgai-admin.sh` birleşik sonucu.
- Fixture'lar: sahte `/proc`, passwd/group/shells/login.defs, sshd_config (Include ve Match ile), sudoers; PATH başına konan sahte `systemctl`, `df`, `stat`, `journalctl`; testte üretilen sertifikalar (geçerli, yakında dolacak, süresi dolmuş, henüz geçerli olmayan, DER); geçici yedekleme dizinleri.
- Bu ortamda (Windows, Git Bash 5.2) çalıştırıldı. WSL başlatılmadı; test, WSL başlatıcısını (`System32\bash.exe`) reddeder.
- `NOT_RUN`: ShellCheck (kurulu değil), gerçek Ubuntu/WSL çalıştırması, gerçek systemd/journald, `ssl_checker.sh --remote`, Windows'ta world-writable tespitinin kendisi (NTFS'te POSIX izin biti yok), gerçek sistem dizinlerinin yedeklenmesi.
