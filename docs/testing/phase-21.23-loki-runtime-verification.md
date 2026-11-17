# Faz 21.23 - SGAI-MON01 Loki Runtime Doğrulaması

**Tarih:** 2026-11-17 · **Pencere:** 19:31 - 19:47 (+03:00) · **Sonuç:** `RUNTIME_PARTIAL`
Loki (`grafana/loki:3.4.2`) depo yapılandırmasıyla bir kez çalıştırıldı, doğrulandı, durduruldu ve konteyneri kaldırıldı. Servis `DEPLOYED` değildir. 24 saat sonra silme `NOT_VERIFIED`.

> Sınırlar: Docker Desktop kullanıcı tarafından açıktı; başlatılmadı, durdurulmadı, ayarı değiştirilmedi. WSL başlatılmadı. Yalnızca `grafana/loki:3.4.2` çekildi ve yalnızca `loki` servisi çalıştı. `down -v`, volume silme ve prune yok. Proje dışı konteyner, volume, network ve imajlara (Supabase/fitlog dahil) dokunulmadı. `loki.yml`, monitoring Compose dosyası, `service-registry.json` ve testler değiştirilmedi.

Bu faz, Faz 21.19 Bölüm B'nin (Docker daemon erişilemediği için `NOT_RUN`) yeniden çalıştırılmasıdır.

## 1. Denemeler

| Deneme | Zaman (+03:00) | Host kullanılabilir RAM | Sonuç |
|---|---|---|---|
| 1 | 2026-11-17 16:50 | 607 - 799 MiB | `BLOCKED` (2 GiB eşiği) |
| 2 | 2026-11-17 16:57 | 353 - 659 MiB; Supabase/fitlog konteynerleri yeniden çalışıyordu | `BLOCKED` |
| 3 (ön ölçüm) | 2026-11-17 18:22 | 186 - 1.421 MiB | eşik altında; başlatılmadı |
| 3 | 2026-11-17 19:31 - 19:33 | 2.680 - 2.799 MiB (8 ölçüm) | eşik geçildi (normal 2 GiB eşiği); bu belge |

## 2. Başlangıç denetimi ve ön kontroller (B0)

- HEAD `050c568`, `master`, 19 commit, ağaç temiz, staged yok, remote yok.
- Korunan dosyaların SHA-256 özetleri kaydedildi ve sonda aynı çıktı: `monitoring/config/loki.yml`, `docker/compose/monitoring/docker-compose.yml`, `operations/phase-21/service-registry.json`, `tests/phase_21/test_loki_retention_config.py`.

| Kontrol | Sonuç |
|---|---|
| Docker daemon | erişilebilir: server 28.3.2, Docker Desktop, çekirdek 5.15.167.4-microsoft-standard-WSL2 |
| Docker VM belleği | 8.166.682.624 bayt (~7,6 GiB), 20 CPU |
| Mevcut konteynerler | 12, hepsi `exited`: 11 `supabase_*_fitlog` ve bir eski konteyner |
| `grafana/loki:3.4.2` | yerelde yoktu; bu fazda çekildi (151 MB) |
| `sgai_loki_data` | yoktu (`no such volume`); bu fazda `up` ile oluşturuldu |
| Port 3100 | dinleyen yok |
| Profil / servis | `logging` / `loki` |
| Bellek limiti | 512 MiB, 0,25 CPU |
| Config mount | `monitoring/config/loki.yml` -> `/etc/loki/config.yml`, salt okunur, depo içinde |
| `compose ... --profile logging config --quiet` | çıkış 0 (aşağıdaki nota bakın) |

Not: Compose dosyası Grafana parolasını varsayılansız istediği için (`${GRAFANA_ADMIN_PASSWORD:?...}`) yalnızca `loki` hedeflenen komutlar da bu değişkeni çözümlüyor. Komutlarda kabuk ortamında gizli olmayan bir yer tutucu değer verildi; dosyaya yazılmadı, Grafana başlatılmadı.

## 3. Port override (4.1)

Compose dosyası Loki için port yayınlamadığı için depo dışında geçici bir override kullanıldı ve iş bitince silindi:

```yaml
services:
  loki:
    ports:
      - "127.0.0.1:3100:3100"
```

**Etkisiz kaldı:** konteynerin port tablosu `{"3100/tcp":[]}` oldu, host'tan `127.0.0.1:3100` isteği yanıt vermedi (`000`). Neden: servis yalnızca `sgai_mon_net` ağında ve bu ağ `internal: true`; Docker iç ağlardaki konteynerler için host portu bağlamıyor. Compose dosyası değiştirilmedi. Bu yüzden tüm HTTP istekleri konteynerin içinden, imajdaki BusyBox `wget` ile `127.0.0.1:3100` adresine yapıldı (`docker exec`). B6'daki push isteği de bu yolla gönderildi; bu, görevde öngörülen host yolundan bir sapmadır.

## 4. B1 - `-verify-config`

`docker run --rm -v <loki.yml>:/etc/loki/config.yml:ro grafana/loki:3.4.2 -config.file=/etc/loki/config.yml -verify-config`
Çıkış 0. Çıktı: `level=info ... caller=main.go:87 msg="config is valid"`. Uyarı yok. **`VERIFIED`**

## 5. B2 - Başlatma

- `docker compose ... --profile logging up -d loki`: `sgai_mon_net` ağı, `sgai_loki_data` volume'u ve Loki konteyneri oluşturuldu ve başladı (19:34:34).
- Log: `msg="Loki started" startup_time=488.288617ms`.
- `/ready`: 90 saniyelik pencerede host'tan ulaşılamadı (bölüm 3). Konteyner içinden 19:37:2x'te `503`, 19:37:33'te `200 ready`; yani hazır olma yaklaşık 3 dakika sürdü, 90 saniye içinde **gözlenmedi**.
- `RestartCount=0`. Bellek 50,39 MiB / 512 MiB (%9,84).
- Durum: konteynerin açılması **`VERIFIED`**; 90 saniye içinde hazır olma **`NOT_OBSERVED`**.

## 6. B3 - Etkin yapılandırma (`GET /config`)

| Ayar | Beklenen (`loki.yml`) | Runtime | Eşleşme |
|---|---|---|---|
| `compactor.retention_enabled` | `true` | `true` | evet |
| `limits_config.retention_period` | `24h` | `1d` | evet (aynı süre, Loki biçimi) |
| `compactor.compaction_interval` | `10m` | `10m0s` | evet |
| `compactor.retention_delete_delay` | `2h` | `2h0m0s` | evet |
| `compactor.delete_request_store` | `filesystem` | `filesystem` | evet |
| `compactor.working_directory` | `/loki/compactor` | `/loki/compactor` | evet |
| `common.path_prefix` | `/loki` | `/loki` | evet |
| `common.storage.filesystem` | `/loki/chunks`, `/loki/rules` | aynı | evet |
| schema `period` | `24h` | `1d` | evet |
| schema `object_store` | `filesystem` | `filesystem` | evet |
| schema `store` / `schema` / `from` | `tsdb` / `v13` / `2025-01-01` | aynı | evet |

`retention_period` 3.4.2'de de `limits_config` altında. Hiçbir ayar sessizce varsayılana çekilmedi. Yapılandırmada olmayan, varsayılandan gelen değerler: `apply_retention_interval: 15m0s`, `delete_request_store_key_prefix: index/`, TSDB dizinleri `/loki/tsdb-shipper-active` ve `/loki/tsdb-shipper-cache`, `common.instance_addr` boş. **`VERIFIED`**

## 7. B4 - Kullanıcı ve sahiplik

- `docker inspect`: `Config.User=10001`.
- `docker exec ... id`: `uid=10001(loki) gid=10001(loki) groups=10001(loki)`.
- `ls -ln /loki`: `chunks`, `compactor`, `rules`, `rules-temp`, `tsdb-shipper-active`, `tsdb-shipper-cache`, `wal`; hepsinin sahibi `10001 10001`. `/loki` dizininin sahibi de `10001 10001`.

**`VERIFIED`** (doğrudan gözlem). Adlandırılmış volume imajdaki sahipliği devraldı; ek yetki gerekmedi.

## 8. B5 - Compactor

- `GET /services`: `compactor => Running` (diğer 16 modülle birlikte).
- Log: `compactor is ACTIVE in the ring`, ardından `waiting 10m0s for ring to stay stable ... before starting compactor` (16:34:40 UTC).
- İlk döngü (16:45:18 UTC): `compactor startup delay completed`, `compactor started`, `mark processor started workers=150 delay=2h0m0s`, `overall smallest retention period 1794847518.213 ...`. Bu değer döngü anından tam 86.400 saniye (24 saat) öncesidir.
- `GET /metrics` (yalnızca görülen adlar):
  - `loki_boltdb_shipper_compactor_running 1`
  - `loki_boltdb_shipper_compact_tables_operation_total{status="success"} 1`
  - `loki_boltdb_shipper_compact_tables_operation_last_successful_run_timestamp_seconds 1.7949339182128792e+09`
  - `loki_compactor_apply_retention_operation_total{status="success"} 1`
  - `loki_compactor_apply_retention_last_successful_run_timestamp_seconds 1.7949339182134376e+09`
  - `loki_boltdb_shipper_retention_sweeper_marker_files_deleted_total{from="filesystem_2025-01-01"} 0`
  - `loki_compactor_pending_delete_requests_count 0`

Bir compaction ve bir retention uygulama döngüsü başarıyla çalıştı; silinecek veri yoktu. **`VERIFIED`**

## 9. B6 - Uçtan uca log akışı

- `POST /loki/api/v1/push`, etiketler `{job="sgai_phase_21_23_smoke", host="SGAI-MON01"}`, üç satır, zaman damgası o an (ns): `HTTP/1.1 204 No Content`.
- `GET /loki/api/v1/query_range`: `status=success`, bir akış, satırlar `phase 21.23 smoke line 1`, `2`, `3`. Loki akışa `service_name` ve `detected_level` etiketlerini kendisi ekledi.
- `GET /loki/api/v1/labels`: `["host","job","service_name"]`.

**`VERIFIED`** (istekler konteyner içinden; bölüm 3).

## 10. B7 - Ring ve `instance_addr`

- `GET /ring`: tek örnek, `ACTIVE`, adres Docker iç ağındaki `eth0` adresinden otomatik seçildi (port 9095).
- Log: ring, memberlist veya adres ile ilgili uyarı yok. Tek ilgili satır açılıştaki geçici `error getting ingester clients err="empty ring"`; ring oluşmadan önce yazıldı ve tekrarlanmadı.
- `instance_addr`'ın olmaması bu çalıştırmada **etkisi gözlenmedi**. Bu, başka ağ düzenlerinde sorun çıkmayacağı anlamına gelmez. **`VERIFIED`** (bu çalıştırma için)

## 11. B8 - Kalıcılık

- `compose ... stop loki` -> konteyner `exited`; `compose ... start loki` -> 20 saniye sonra `ready`.
- Aynı sorgu üç satırı yine döndürdü.
- `RestartCount=0`, bellek 49,73 MiB / 512 MiB (%9,71).

Veri `sgai_loki_data` volume'unda kalıcı. **`VERIFIED`**

## 12. B9 - Temizlik

- Loglar depo dışına kaydedildi: 274 satır, 6 `error` satırı. Bunların biri açılıştaki geçici `empty ring` satırı, dördü durdurma anındaki `context canceled`, biri yeniden başlatmadaki `empty ring`.
- `compose ... stop loki`, ardından `compose ... rm -f loki` (`-v` yok).
- Geçici override dosyası silindi.
- Proje konteyneri kalmadı. Proje dışı 12 konteyner başlangıçtakiyle aynı adlarla ve aynı `exited` durumunda.

Bu fazda oluşan ve kalan Docker kaynakları:

| Kaynak | Durum |
|---|---|
| `grafana/loki:3.4.2` imajı | kaldı (151 MB) |
| `sgai_loki_data` volume'u | **korundu**; içinde üç smoke test satırı, TSDB index ve WAL var |
| `sgai_mon_net` ağı | kaldı (`internal: true`); `rm` ağları kaldırmaz |

Kaldırılan veya değişen proje dışı kaynak yok.

## 13. Host belleği (her adımdan sonra)

| Zaman | Host kullanılabilir RAM | Loki |
|---|---|---|
| 19:37 (B2) | 2.204 MiB | 50,39 MiB |
| 19:39 (B6/B7) | 2.190 MiB | 62,05 MiB |
| 19:40 - 19:45 (B5 bekleme, 30 sn'de bir) | 2.194 - 2.274 MiB | |
| 19:46 (B8) | 2.051 MiB | 49,73 MiB |

1 GiB eşiğinin altına düşülmedi; Loki limitin %90'ına yaklaşmadı. GPU kullanılmadı.

## 14. Repository bütünlüğü

- Runtime adımlarından sonra `git status --short` boştu; config mount depoya yazmadı.
- Dört korunan dosyanın SHA-256 özetleri aynı.
- 21/21 test dosyası PASS, 6/6 doğrulayıcı VALID.

## 15. Faz 21.18'in doğrulanamayan maddeleri

| Madde | 21.19 durumu | 21.23 durumu | Kanıt |
|---|---|---|---|
| `loki -verify-config` | NOT_VERIFIED | VERIFIED | çıkış 0, `config is valid` |
| Konteynerin açılması | NOT_VERIFIED | VERIFIED | `Loki started`, `RestartCount=0`, `/ready` 200 (iç, yaklaşık 3 dk) |
| Compactor'ın çalışması | NOT_VERIFIED | VERIFIED | `compactor started`; compaction ve apply_retention `success` = 1 |
| uid 10001 ve `/loki` sahipliği | NOT_VERIFIED | VERIFIED | `id` -> `uid=10001(loki)`; `ls -ln /loki` -> `10001 10001` |
| `instance_addr` etkisi | NOT_VERIFIED | VERIFIED (bu çalıştırmada etkisi gözlenmedi) | ring `ACTIVE`, adres otomatik; uyarı yok |
| 24 saat sonra silme | NOT_VERIFIED | NOT_VERIFIED | kapsam dışı; beklenmedi, ayar kısaltılmadı |

## 16. Son karar ve gerekçe

**`RUNTIME_PARTIAL`.** Loki depo yapılandırmasıyla açıldı; etkin yapılandırma birebir eşleşiyor; compactor ve retention döngüsü, push/query ve kalıcılık doğrulandı. `RUNTIME_VERIFIED` verilmedi, çünkü:

1. Host üzerinden HTTP erişimi sağlanamadı (iç ağda port yayını etkisiz); bütün istekler konteyner içinden yapıldı.
2. `/ready` 90 saniye içinde gözlenmedi; yaklaşık 3 dakikada hazır oldu.

## 17. Kalan riskler

- Loki'ye host'tan veya başka servislerden erişim yolu yok: `sgai_mon_net` iç ağ ve Loki'ye log gönderen bileşen tanımlı değil. Erişim tasarımı ayrı bir karar.
- Hazır olma süresi (~3 dakika) ileride bir healthcheck eklenirse `start_period` için dikkate alınmalı.
- `sgai_loki_data` içinde smoke test verisi duruyor; retention etkinse yaklaşık 24-26 saat sonra silinmesi beklenir. Bu doğrulanmadı.
- `apply_retention_interval` runtime'da `15m0s`; `loki.yml` bunu ayarlamıyor.
