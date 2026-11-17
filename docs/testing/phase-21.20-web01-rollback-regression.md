# Faz 21.20 - SGAI-WEB01 Rollback Regresyon Testi ve Tracker Uzlaştırması

**Tarih:** 2026-11-17 · **Durum:** `STATICALLY_VALIDATED` (yapılandırma tutarlılığı). Hiçbir rollback adımı çalıştırılmadı; hiçbir öğe `RUNTIME_VERIFIED` veya `DEPLOYED` değil.

> Sınırlar: Docker Desktop/Engine, WSL ve Ubuntu başlatılmadı; Nginx çalıştırılmadı; paket kurulmadı; ağ bağlantısı yok. `service-registry.json`, rollback kılavuzu, `loki.yml` ve Compose dosyaları yalnızca okundu. Commit, stage veya push yapılmadı.

Başlangıç: HEAD `f6e85a6`, 17 commit, staged dosya yok. Çalışma ağacında Linux toolkit çalışmasının (artık Faz 21.21) commit edilmemiş 5 değişmiş ve 14 yeni dosyası vardı. Sahibinin kararıyla ("üzerine devam et") bu değişiklikler korunarak çalışıldı.

## A. Kapsam

Faz 21.17'deki 29 kontrol artık iki kalıcı testte:

| 21.17 kontrolü | Kalıcı test | Durum |
|---|---|---|
| 1-13 (Loki) | `tests/phase_21/test_loki_retention_config.py` | kapsandı (Faz 21.18) |
| 14-20 (WEB01 registry, Host başlığı, rollback alanları, yasak komutlar, Compose dosyası) | `tests/phase_21/test_web01_rollback_config.py` | kapsandı (Faz 21.20) |
| 21-29 (rollback kılavuzunun 9 adımı) | `tests/phase_21/test_web01_rollback_config.py` | kapsandı (Faz 21.20) |

Kaynak: Faz 21.17'nin depo dışındaki geçici betiği hâlâ okunabiliyordu ve kontrol tanımları oradan alındı. Betik depoya kopyalanmadı. `SOURCE_NOT_FOUND` olan kontrol yok.

## B. Test tasarımı

- **Okunan dosyalar:** `operations/phase-21/service-registry.json`, `docs/operations/phase-21-rollback-guide.md`, `docker/compose/web/docker-compose.yml`, `web/nginx/conf.d/health.conf`. Test sonunda dört dosya yeniden okunur ve ilk okumayla karşılaştırılır.
- **JSON:** `object_pairs_hook` yinelenen anahtarı reddeder; bozuk sözdizimi `JSONDecodeError` verir.
- **Markdown ayrıştırma:**
  - `## SGAI-WEB01 (nginx and portal)` bölümü başlık düzeyine göre bulunur; içindeki `### Safety limits` ve `### Rollback steps` alt bölümleri de öyle.
  - Adımlar, numaralı liste öğeleri olarak okunur (`N. **Başlık**`, girintili devam satırları dahil).
  - Her adım için sıra (1..9), kalın başlık, en az bir komut (kod parçası) ve adıma özgü içerik anahtar sözcüklerle kontrol edilir; tam metin eşleşmesi yapılmaz.
- **Yasak komut ile uyarı ayrımı:**
  - Bir kod parçası, aynı cümlecikte (`. ! ? : ;` sonrasından itibaren) önünde `never`, `no`, `not`, `without` veya `do not` geçiyorsa **uyarı** sayılır.
  - Böylece "Never use `docker compose down -v`" bir uyarıdır; "Then run `docker compose ... down -v`" ise çalıştırılacak komuttur ve hata verir.
  - Kontrol edilen yasak kalıplar: `docker compose down -v`/`--volumes`, `docker volume rm`, `docker system prune`, `docker volume prune`, her türlü `docker ... prune`, `rm -rf`, `git reset --hard`, `git clean`. Çitli kod blokları her zaman komut sayılır.

## C. Test kanıtı

| Kontrol | Sonuç |
|---|---|
| Gerçek dosyalarla pozitif test | PASS |
| Bellekte negatif senaryo | 63: registry 20, Compose/health.conf/bölüm adı 3, kılavuz 37, bütünlük 3 (yinelenen anahtar, bozuk JSON, eksik dosya) |
| 16 kontrolün her biri için en az bir negatif senaryo | evet (test bunu kendisi doğrular) |
| Depo dışındaki geçici kopyalarda dosya düzeyinde senaryo | 6/6 yakalandı: health_check silinmiş, yinelenen JSON anahtarı, adıma `docker volume rm` eklenmiş, 4. adım silinmiş, Compose'dan Host başlığı silinmiş, kılavuz dosyası yok. Kopyalar silindi |
| Korunan dosyaların SHA-256 özetleri (testlerden önce/sonra) | aynı (41 dosya: registry, kılavuz, `loki.yml`, iki Compose dosyası, `health.conf`, tüm test dosyaları ve bekleyen toolkit dosyaları) |
| Tüm test dosyaları | 21/21 PASS (19 takip edilen + `test_linux_toolkit.py` + yeni test); 6/6 doğrulayıcı VALID |
| `test_repo_integrity` yol sayısı | 77 -> 79: yeni test `docs/operations/phase-21-rollback-guide.md` ve `web/nginx/conf.d/health.conf` yollarını ilk kez okuyor |
| `docker compose config`, `nginx -t`, healthcheck'in gerçek imajla çalışması, rollback adımları | NOT_RUN |

## D. Sınırlar

- Test yalnızca kaydın ve kılavuzun birbirleriyle ve Nginx/Compose yapılandırmasıyla tutarlı olduğunu kanıtlar.
- Rollback'in gerçekten çalıştığı, 8088 portunun serbest kaldığı, logların toplandığı ve healthcheck'in `nginx:1.27.5-alpine` imajında çalıştığı doğrulanmadı.
- Negasyon tespiti dil tabanlıdır: "not" içeren ama yasaklamayan bir cümledeki komut uyarı sayılabilir. Bu yüzden zorunlu komutlar ayrıca aranır (3. ve 5. adımın tam komutları, Compose dosyası adı).

## E. Dosya -> faz tablosu (Faz 21.20 sonu, `git status --short`)

| Dosya | Durum | Faz |
|---|---|---|
| `docs/project/deployment-readiness-matrix.md` | M | 21.20 |
| `docs/project/master-execution-tracker.md` | M | ikisi (bkz. Ek A) |
| `docs/project/project-status.md` | M | ikisi (bkz. Ek A) |
| `linux/SGAI-LNX01/README.md` | M | 21.21 |
| `linux/SGAI-LNX01/scripts/common.sh` | M | 21.21 |
| `web/nginx/html/index.html` | M | 21.21 |
| `.gitattributes` | ?? | 21.21 |
| `docs/testing/phase-21.19-linux-toolkit-validation.md` | ?? | 21.21 |
| `docs/testing/phase-21.20-web01-rollback-regression.md` | ?? | 21.20 |
| `linux/SGAI-LNX01/docs/linux-admin-toolkit.md` | ?? | 21.21 |
| `linux/SGAI-LNX01/scripts/` altındaki 10 betik (`backup.sh`, `disk_alert.sh`, `log_analyzer.sh`, `security_audit.sh`, `server_health.sh`, `service_monitor.sh`, `service_recovery.sh`, `sgai-admin.sh`, `ssl_checker.sh`, `user_audit.sh`) | ?? | 21.21 |
| `tests/phase_21/test_linux_toolkit.py` | ?? | 21.21 |
| `tests/phase_21/test_web01_rollback_config.py` | ?? | 21.20 |

Son karar: **`REGRESSION_TESTS_COMPLETE_TRACKER_RECONCILED`**.

## Ek A - Paylaşılan dosyaların hunk ayrımı

21.20 öncesi (yalnızca toolkit) sürümler, 21.20 başlamadan kaydedilen SHA-256 özetleriyle birebir eşleşecek şekilde yeniden kuruldu ve depo dışında tutuldu. HEAD'e göre her iki dosyada da birer git hunk'ı var; ayrım satır düzeyindedir.

`docs/project/master-execution-tracker.md` (hunk `@@ -23,0 +24,6 @@`, yalnızca ekleme; silinen satır yok):

| Eklenen satır | Etiket |
|---|---|
| `Git review, Docker readiness check, blocker audit ("21.14"-"21.16")` | Faz 21.20 |
| `Loki compactor retention + SGAI-WEB01 rollback record ("21.17")` | Faz 21.20 |
| `Loki retention static regression test ("21.18")` | Faz 21.20 |
| `Commit checkpoint + Loki runtime validation ("21.19")` | Faz 21.20 |
| `SGAI-WEB01 rollback regression test + tracker reconciliation ("21.20")` | Faz 21.20 |
| `SGAI-LNX01 Linux administration and Bash automation toolkit ("21.21")` | toolkit (21.21) + numaralandırma düzeltmesi |

`docs/project/project-status.md` (hunk `@@ -48,2 +48,2 @@`):

| Satır | Etiket |
|---|---|
| `SGAI-LNX01` satırı | toolkit (21.21) + numaralandırma düzeltmesi |
| `SGAI-WEB01` satırı | Faz 21.20 |

## Ek B - Numaralandırma düzeltmesi

| Dosya | Önce | Sonra |
|---|---|---|
| tracker, toolkit satırı | `... toolkit ("21.19") \| done, ...` | `... toolkit ("21.21") \| done, ...`; sona tarihli not eklendi: "dated note 2026-11-17: implemented before Phase 21.20, renumbered from 21.19 to 21.21 because 21.19 is the commit checkpoint" |
| `project-status.md`, SGAI-LNX01 satırı | `Phase 21.19 admin toolkit`, `the 21.19 toolkit was not run` | `Phase 21.21 admin toolkit`, `the 21.21 toolkit was not run` |

Değişmeyenler: satırların durum etiketleri (`TESTED_WITH_FIXTURES`, "uncommitted as of 2026-11-17"), `docs/testing/phase-21.19-linux-toolkit-validation.md` bağlantısı (dosya adı hâlâ 21.19) ve toolkit satırındaki "an earlier commit-checkpoint task was also numbered 21.19" notu (checkpoint'i anar). Faz 21.13 satırı değişmedi.

## Ek C - Toolkit commit fazında yapılacaklar

1. `docs/testing/phase-21.19-linux-toolkit-validation.md` dosyasını `phase-21.21-...` olarak yeniden adlandırmak ve bağlantıları güncellemek (tracker satırı, `linux-admin-toolkit.md`).
2. Toolkit belgelerindeki toolkit'i anan "21.19" ifadelerini 21.21 yapmak: `linux-admin-toolkit.md`, `linux/SGAI-LNX01/README.md`, doğrulama belgesi, `common.sh` yorumu, `test_linux_toolkit.py` docstring ve PASS satırı, portal kartı. Checkpoint'i anan "21.19" ifadeleri kalmalı.
3. `.gitattributes` (`*.sh text eol=lf`) etkisini, mevcut takip edilen `.sh` dosyalarının satır sonlarıyla birlikte incelemek.
4. Betik dosya modlarına (`100644` / `100755`) karar vermek.
5. İki işi ayrı commit'lere bölmek: Faz 21.20 için yukarıdaki "Faz 21.20" etiketli satırlar, toolkit için geri kalanlar.
