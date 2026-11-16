# Faz 21.7 - PostgreSQL ve Monitoring Yapılandırma Denetimi ve Düzeltmesi: Doğrulama Raporu

**Tarih:** 2026-11-09 · **Kapsam:** denetim bulguları **H2** (PostgreSQL Compose) ve **H3** (Monitoring Compose) · **Yöntem:** yalnızca yapılandırma incelemesi, kontrollü dosya düzeltmesi ve statik doğrulama
Teknik karar kaydı: [../operations/phase-21.7-db-monitoring-configuration.md](../operations/phase-21.7-db-monitoring-configuration.md) · Kaynak bulgular: [../project/final-audit-report.md](../project/final-audit-report.md)

> Bu rapor bir portföy laboratuvarının statik doğrulamasını anlatır. Hiçbir konteyner, imaj, ağ, volume, PostgreSQL, Prometheus veya Grafana başlatılmadı; Docker Desktop ve WSL başlatılmadı. Statik sonuçlar çalışma zamanı kanıtı değildir.

## 1. Faz 21.7 genel sonuç

| Madde | Sonuç |
|---|---|
| H2 (PostgreSQL `cap_drop: ALL`) | **Statik olarak düzeltildi.** Kök kullanıcı + `cap_drop: ALL` kombinasyonunun resmi entrypoint ile başlayamayacağı kaynak koddan gösterildi; çözüm: non-root `70:70`, hiçbir yetenek geri eklenmedi. Çalışma zamanında doğrulanmadı (`NOT_RUN`). |
| H3 (Monitoring) | **Statik olarak düzeltildi.** Kural dosyası mount edildi, olmayan servisleri gösteren scrape hedefleri kaldırıldı (PLANNED listesine taşındı), Grafana parolası dışarıdan zorunlu hale geldi, provisioning mount edildi, Loki yapılandırma yolu ve 3 günlük saklama düzeltildi. Çalışma zamanında doğrulanmadı. |
| Yeni regresyon testi | `tests/phase_21/test_db_monitoring_config.py`; eski hatalı yapılandırmayı geri getiren 19 mutasyonun 19'unu yakalıyor. |
| Önceki testler | `final_validation`, `test_repo_integrity`, `test_nginx_healthcheck`, `test_frontend`, `test_operational` ve diğerleri PASS. |
| Dağıtım | Hiçbir servis `DEPLOYED` değil. DB01 ve MON01 yapılandırması `STATICALLY_VALIDATED`, dağıtım kapısı `BLOCKED_RESOURCE_LIMIT`. |

## 2. H2 PostgreSQL bulguları

Kaynak: `docker-library/postgres` `docker-entrypoint.sh` ve `16/alpine` Dockerfile (imaj çekmek yasak olduğu için upstream kaynaktan okundu).

1. **`cap_drop: ALL` kök kullanıcıyla sorun çıkarıyor.** Entrypoint kök olarak başlarsa `chown postgres` ve ardından `exec gosu postgres` çalıştırır; bunlar CAP_CHOWN, CAP_FOWNER, CAP_SETUID ve CAP_SETGID ister. Yetenekler tamamen düşürüldüğünde konteynerin çıkması beklenir.
2. **Non-root başlangıçta yetenek gerekmiyor.** Aynı fonksiyon chown/gosu adımlarını yalnızca `uid == 0` ise yapar; diğer kullanıcılarda yalnızca `mkdir -p`, `chmod 00700 "$PGDATA" || :` ve `chmod 03775 /var/run/postgresql || :` çalışır.
3. **İmaj non-root için hazırlanmış.** Dockerfile `PGDATA`'yı `postgres:postgres`, mod `1777` olarak oluşturur ("this 1777 will be replaced by 0700 at runtime (allows semi-arbitrary --user values)"); `/var/run/postgresql` `postgres:postgres`, mod `3777`; Alpine varyantında `postgres` kullanıcısı **uid/gid 70**. Boş bir named volume ilk kullanımda bu dizinin sahipliğini ve modunu devralır.
4. **Healthcheck:** `pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB` doğru veritabanını/kullanıcıyı kontrol ediyordu, ancak başlangıçtaki geçici sunucu yalnızca unix socket'te dinler (`listen_addresses=''`); socket tabanlı sorgu başlatma bitmeden "hazır" diyebilir.
5. **Secret:** `${POSTGRES_PASSWORD:?...}` zorunlu ve varsayılansız; değer depoda yok. Kalan risk: ortam değişkeni `docker inspect` ile görülebilir.
6. **`restart: unless-stopped`:** Docker Desktop açılışında veritabanını otomatik başlatır; kaynak politikasıyla (ağır profiller sırayla) çelişir.
7. **`read_only`:** yok. Eklenirse `/var/run/postgresql` ve `/tmp` için ek yazılabilir alan gerekir; çalıştırmadan kanıtlanamaz.

## 3. H2 uygulanan değişiklikler (`docker/compose/database/docker-compose.yml`)

| Ayar | Önce | Sonra | Gerekçe |
|---|---|---|---|
| `user` | (kök) | `"70:70"` | imajın kendi non-root kullanıcısı; `cap_drop: ALL` ile uyumlu |
| `cap_drop` / `cap_add` | `ALL` / yok | `ALL` / yok | yetenek geri eklenmedi |
| `security_opt` | `no-new-privileges` | aynı | |
| `restart` | `unless-stopped` | `"no"` | kaynak politikası |
| `hostname` + ağ alias | yok | `sgai-db01` | mantıksal sunucu adı Docker DNS'inde çözülür |
| healthcheck | socket üzerinden | `pg_isready -h 127.0.0.1 -p 5432 -U $$POSTGRES_USER -d $$POSTGRES_DB` | TCP; başlatma sırasında yanlış "hazır" olmaz |
| Diğerleri | | değişmedi | imaj `postgres:16.6-alpine`, `internal: true` ağ, yayınlanan port yok, `sgai_db_data`, 0.75 CPU / 1 GiB |

Uygulanmayanlar (gerekçeleriyle teknik kayıtta): `read_only`, kök kullanıcıyla minimal yetenek seti (yalnızca **yedek plan** olarak belgelendi), performans ayarları, `POSTGRES_PASSWORD_FILE`.

## 4. H3 Monitoring bulguları

1. `prometheus.yml` `/etc/prometheus/rules/*.yml` bekliyordu, hiçbir şey mount edilmemişti (kural dosyası gerçek konumu: `monitoring/config/alerts.yml`).
2. İki scrape işi (`node-exporter:9100`, `postgres-exporter:9187`) olmayan servisleri gösteriyordu; kalıcı olarak düşük hedef ve yanıltıcı `up == 0` alarmı üretirdi.
3. Grafana'da parola yönetimi yoktu (imaj varsayılanı `admin`/`admin`).
4. Grafana provisioning ve dashboard dizinleri mount edilmemişti; provisioning dizini hiç yoktu.
5. **Loki yapılandırması yok sayılırdı:** imaj `-config.file=/etc/loki/local-config.yaml` ile başlar, proje dosyası `/etc/loki/config.yml` olarak mount edilmişti.
6. Prometheus varsayılan 15 gün saklıyordu; plan 3 gündü.
7. Grafana verisi için volume yoktu; üç serviste `cap_drop`/healthcheck yoktu.
8. `alerts.yml` özetleri "planlı hedef" diyordu; `DiskUsageCritical` node exporter olmadan hiç tetiklenmez.
9. Ağ `internal: true`: Grafana/Prometheus ana makineden erişilemez (tasarım gereği; erişim yolu yok).

## 5. H3 uygulanan değişiklikler

| Dosya | Değişiklik |
|---|---|
| `docker/compose/monitoring/docker-compose.yml` | alerts mount'u; Prometheus `command` (varsayılan bayraklar + `--storage.tsdb.retention.time=3d` + `--storage.tsdb.retention.size=512MB`); Grafana ortam değişkenleri (`GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_ADMIN_PASSWORD:?...}`, kullanıcı varsayılanı `sgai_admin`, kayıt/anonim erişim/analitik kapalı), provisioning ve dashboard mount'ları, `sgai_grafana_data` volume'u; Loki `command`; üç serviste `cap_drop: ALL` + `no-new-privileges`; Prometheus ve Grafana healthcheck'leri |
| `monitoring/config/prometheus.yml` | yalnızca `prometheus` ve `grafana` işleri; placeholder işler kaldırıldı |
| `monitoring/config/planned-scrape-targets.md` (yeni) | PLANNED hedefler (Loki, node/postgres exporter, cAdvisor, Nginx, AI demo, Alertmanager) |
| `monitoring/config/alerts.yml` | özet metinleri doğrulandı/düzeltildi |
| `monitoring/provisioning/datasources/prometheus.yml`, `.../dashboards/dashboards.yml` (yeni) | Prometheus veri kaynağı, dashboard sağlayıcısı |
| `docker/compose/monitoring/.env.example` (yeni) | yalnızca yer tutucu (`SET_ONLY_IN_LOCAL_UNTRACKED_ENV`) |
| `docker/compose/monitoring/README.md` (yeni), `docker/compose/database/README.md`, `architecture/monitoring-architecture.md`, iki `phase-21-*-deployment.md` | belge güncellemeleri |

Grafana sırrı: gerçek `.env` Git'te ignore edilir (`docker/**/.env`); parola eksikse `docker compose config` "required variable" hatasıyla durur (aşağıda doğrulandı). Parola yalnızca Grafana veritabanı ilk oluşturulurken uygulanır.

## 6. Yeni regresyon testleri

`tests/phase_21/test_db_monitoring_config.py` (statik, Docker gerektirmez):

- PostgreSQL: `cap_drop: ALL`, `cap_add` yok, `no-new-privileges`, non-root `70:70` + Alpine imajı, yayınlanan port yok, `internal` ağ, `restart: "no"`, volume/PGDATA, zorunlu parola (varsayılan yok), healthcheck'in doğru kullanıcı/veritabanı ve TCP'yi kontrol etmesi.
- Prometheus: mount kaynaklarının var olması ve `:ro`, `rule_files` desenlerinin mount edilen kural dosyalarıyla eşleşmesi ve kural dosyalarının geçerli olması, mount edilen her kuralın yüklenmesi, retention bayrağı.
- Scrape hedefleri: yalnızca Prometheus'un kendisi veya aynı profil/ağdaki Compose servisleri; placeholder iş yok; PLANNED belgesi mevcut.
- Grafana: parola zorunlu ve varsayılansız, varsayılan kullanıcı `admin` değil, anonim/kayıt kapalı, hardcoded kimlik bilgisi yok, provisioning mount'ları ve yolların tutarlılığı, dashboard JSON'larının geçerliliği.
- Loki: `command` ve mount yolu tutarlı.
- Ortam: `.env.example` dosyalarında gizli görünümlü anahtarlar yalnızca yer tutucu içerir; gerçek `.env` dosyaları Git tarafından ignore edilir, `.env.example` dosyaları ignore edilmez, takip edilen `.env` yok.
- SQL: migration ve izleme sorguları için statik sözdizimi kontrolü (`sqlparse` varsa, yoksa parantez/sonlandırma kontrolü).

Mutasyon doğrulaması: kök kullanıcı, `cap_add`, `cap_drop` kaldırma, `-h` olmayan healthcheck, yanlış veritabanı, varsayılan parola, yayınlanan port, `unless-stopped`, kural mount'unu kaldırma, yanlış mount yolu, placeholder iş, olmayan hedef, başka profildeki hedef, Grafana'da düz/varsayılan parola, provisioning mount'unu kaldırma, Loki `command` kaldırma, retention kaldırma ve `.env.example`'a gerçek görünümlü parola: **19/19 yakalandı**, değişmemiş yapılandırma PASS.

## 7. Test sonuçları tablosu

| Kontrol | Durum | Not |
|---|---|---|
| `docker compose config --quiet` web / database / monitoring (süreç için yer tutucu parola değişkeni ile) | PASS | yalnızca Compose CLI; daemon kullanılmadı |
| aynı komut parola değişkenleri **olmadan** (database, monitoring) | PASS (beklenen hata) | "required variable POSTGRES_PASSWORD / GRAFANA_ADMIN_PASSWORD" |
| `--profile minimal` ve `--profile logging` ile monitoring config | PASS | |
| Çözülen DB yapılandırması (`user 70:70`, `cap_drop ALL`, alias, `restart "no"`) | PASS | `docker compose config` çıktısı |
| Prometheus, alert, Loki, Alertmanager, Grafana provisioning YAML sözdizimi | PASS | `yaml.safe_load` |
| 6 dashboard JSON parse | PASS | |
| SQL statik kontrol (migration + 5 izleme sorgusu) | PASS | PostgreSQL ile doğrulanmadı |
| Ortam değişkeni / secret / `.env` kontrolleri | PASS | `git check-ignore`, `git ls-files` |
| Mount yolu ve Compose bağımlılık/profil kontrolleri | PASS | yeni test içinde |
| Secret taraması (19 değişen/yeni dosya) | PASS | bulgu yok |
| `git diff --check` | PASS | |
| Python sözdizimi (`py_compile`) | PASS | |
| `tests/phase_21/test_db_monitoring_config.py` | PASS | yeni |
| `final_validation.py` | PASS | |
| `test_repo_integrity.py` | PASS | |
| `test_nginx_healthcheck.py` | PASS | statik |
| `test_frontend.py` ve `test_frontend_a11y.py` | PASS | |
| `test_operational.py` | PASS | |
| Faz 04–10 testleri, ağ planı testi, `validate_database_design.py`, `validate_monitoring.py` | PASS / VALID | |
| Temiz klon **simülasyonu** (yapılacak commit'in kopyası, 489 dosya) | PASS 22/22 | gerçek `git clone` değil; commit sonrası ayrıca denenmeli |
| `promtool check config` / `check rules` | NOT_RUN | araç kurulu değil, imaj çekilmedi |
| `loki -verify-config` | NOT_RUN | |
| `pg_isready`, PostgreSQL başlatma, volume sahipliği | NOT_RUN | |
| Grafana provisioning yükleme, healthcheck'ler | NOT_RUN | |
| Docker daemon / konteyner testleri | BLOCKED | motor çalışmıyor; başlatılmadı |

## 8. Değiştirilen ve oluşturulan dosyalar

**Değiştirilen (12):** `docker/compose/database/docker-compose.yml`, `docker/compose/database/README.md`, `docker/compose/monitoring/docker-compose.yml`, `monitoring/config/prometheus.yml`, `monitoring/config/alerts.yml`, `architecture/monitoring-architecture.md`, `docs/operations/phase-21-database-deployment.md`, `docs/operations/phase-21-monitoring-deployment.md`, `docs/project/deployment-readiness-matrix.md`, `docs/project/final-audit-report.md`, `docs/project/master-execution-tracker.md`, `docs/project/phase-21-execution-tracker.md`.
**Oluşturulan (7 yol):** `docker/compose/monitoring/.env.example`, `docker/compose/monitoring/README.md`, `monitoring/config/planned-scrape-targets.md`, `monitoring/provisioning/datasources/prometheus.yml`, `monitoring/provisioning/dashboards/dashboards.yml`, `docs/operations/phase-21.7-db-monitoring-configuration.md`, `tests/phase_21/test_db_monitoring_config.py` (+ bu rapor).
Not: denetim raporunda "C1 uncommitted" ifadesi, commit `a3e28ff` sonrası güncellendi.

## 9. Düzeltilmeyen sorunlar

H4 (RAM ve Docker motoru); A1–A10 (BKP01 adresi, yedekleme aracı, DNS adları, güvenlik duvarı akışları, sunucu sayısı, kaynak değerleri, hipervizör, durum sözlüğü); A3 (veritabanı için istemci yolu yok); Grafana/Prometheus için arayüz erişim yolu yok (`internal: true`); Alertmanager yok; dashboard'lar yer tutucu; Loki'de `retention_period` compactor olmadan etkisiz ve `common.storage` tanımsız; PostgreSQL ayar değerleri uygulanmadı; TLS/denetim günlüğü/yedekleme yok; imajlar digest ile sabitlenmedi, zafiyet taraması yok; README faz numaraları ve IP planı bilerek değiştirilmedi.

## 10. Runtime doğrulaması yapılmayan konular

PostgreSQL'in uid 70 ile ve `cap_drop: ALL` altında boş bir named volume'da başlaması; `pg_isready` TCP kontrolü; Prometheus'un yapılandırmayı/kural dosyasını kabul etmesi; Grafana'nın provisioning'i yükleyip dashboard'ları göstermesi; BusyBox `wget` (Prometheus) ve `curl` (Grafana) ile healthcheck'ler; Loki'nin proje yapılandırmasını kabul etmesi; parola ortam değişkeninin uygulanması; hiçbir imaj çekilmedi.
**Kanıt sınırı:** PostgreSQL entrypoint/Dockerfile `master` dalındaki `16/alpine3.23` varyantından okundu (tam `16.6-alpine` imajı değil); ilgili satırlar yıllardır sabit ama bu bir varsayımdır. Prometheus 3.2.1, Grafana 11.5.2 ve Loki 3.4.2 Dockerfile'ları etiketlerinden okundu.

## 11. Kaynak ve güvenlik değerlendirmesi

- Bu fazda kaynak tüketen hiçbir işlem yapılmadı (model eğitimi, imaj çekme, konteyner, WSL yok). Yalnızca birkaç KB'lık upstream metin dosyası tarayıcıdan okundu.
- Yapılandırılmış sınırlar: PostgreSQL 0.75 CPU / 1 GiB; Prometheus 512 MiB + Grafana 384 MiB = 896 MiB (`minimal`); Loki +512 MiB. Son ölçülen kullanılabilir RAM 768 MiB (2026-11-09) ve **güncel varsayılmamalı**; yeni ölçüm alınmadı. Dağıtım `BLOCKED_RESOURCE_LIMIT` olarak kalır.
- Güvenlik: tüm yeni servislerde yetenekler düşürüldü, ayrıcalık yükseltme kapalı, non-root imajlar, yayınlanan port yok, yalnızca iç ağ, parolalar depoda yok ve varsayılansız. Kalan riskler: `docker inspect` ile görülebilen ortam değişkenleri, TLS yok, imaj digest'i yok.
- Supabase/fitlog kaynaklarına, mevcut konteyner/volume/ağlara dokunulmadı; `prune` komutu çalıştırılmadı.

## 12. Git durumu

Commit, `git add`, reset, clean veya stash yapılmadı; stage durumu değişmedi (staged dosya yok). Son commit: `151d4dd`.
`git status --short`: 12 değiştirilmiş dosya (` M`), `??` olarak `docker/compose/monitoring/.env.example`, `docker/compose/monitoring/README.md`, `docs/operations/phase-21.7-db-monitoring-configuration.md`, `monitoring/config/planned-scrape-targets.md`, `monitoring/provisioning/`, `tests/phase_21/test_db_monitoring_config.py` (+ bu rapor). `git diff --stat`: 12 dosya, 118 ekleme, 29 silme (izlenmeyen dosyalar hariç).

## 13. Bir sonraki faz önerisi

1. Bu değişiklikleri gözden geçirip commit etmek (kullanıcı kararı), ardından gerçek `git clone` ile yeniden doğrulamak.
2. Kullanıcının onayıyla taze, salt okunur kaynak ölçümü; ardından SGAI-WEB01'in tek başına ilk dağıtım adayı olarak ele alınması (Faz 21.5 düzeltmeleri hazır). Veritabanı ve monitoring, RAM payı doğrulanana kadar bekler.
3. Tasarım kararları (onay gerektirir): veritabanı için istemci yolu (A3), Grafana/Prometheus arayüz erişim yolu, Alertmanager'ın gerekip gerekmediği, Loki yapılandırmasının `-verify-config` ile doğrulanması.
4. İlk onaylı çalıştırmada bu raporun "NOT_RUN" listesinin sırayla kapatılması (önce PostgreSQL'in non-root başlangıcı, sonra Prometheus/Grafana).
