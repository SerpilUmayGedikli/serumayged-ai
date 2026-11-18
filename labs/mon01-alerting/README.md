# mon01-alerting: SGAI-MON01 alarm zinciri laboratuvarı

Bu laboratuvar ilk mimarinin iki gereksinimini küçük ölçekte kanıtlamayı hedefler:

- Modül 8: "PostgreSQL durduğunda alarm ve sistem yöneticisine bildirim."
- Modül 5: "AI API servisi çöktüğünde e-posta uyarısı." (Bu laboratuvarda yalnızca PostgreSQL zinciri vardır; AI API servisi kapsam dışıdır.)

Zincir: `postgres (SGAI-DB01) -> postgres-exporter -> prometheus (kural) -> alertmanager (yönlendirme) -> mailpit (SMTP test alıcısı)`.

Bu laboratuvar **gerçek bir posta sunucusu değildir.** Mailpit yalnızca laboratuvar içi bir SMTP alıcısıdır. Postfix ve Dovecot `DESIGNED` olarak kalır. Mevcut monitoring Compose dosyası (`docker/compose/monitoring/docker-compose.yml`) bu fazda değiştirilmedi.

## Dosyalar

| Dosya | Görev |
| --- | --- |
| `docker-compose.yml` | Beş servis, laboratuvar ağı (`internal: true`), PostgreSQL volume'u |
| `prometheus/prometheus.yml` | Scrape ve değerlendirme 5 sn; üç hedef; alertmanager adresi |
| `prometheus/rules/sgai-alerts.yml` | Üç alarm: `SgaiPostgresDown`, `SgaiTargetDown`, `SgaiPostgresConnectionsHigh` |
| `alertmanager/alertmanager.yml.tmpl` | Yönlendirme, iki alıcı, `send_resolved`, inhibit kuralı; gizli değer yok |
| `run.ps1` | `up` (promtool/amtool denetimi dahil), `test` (A1–A12), `down`, `all` |

## Görüntüler

| Servis | Görüntü | Kaynak |
| --- | --- | --- |
| postgres | `postgres:16.6-alpine` | `docker/compose/database/docker-compose.yml` ile aynı |
| postgres-exporter | `prometheuscommunity/postgres-exporter:v0.20.1` | Docker Hub sayfasında listelenen en yeni sürüm (sapma, aşağıda) |
| prometheus | `prom/prometheus:v3.2.1` | `docker/compose/monitoring/docker-compose.yml` ile aynı etiket |
| alertmanager | `prom/alertmanager:v0.35.0` | Docker Hub sayfasında listelenen en yeni sürüm (sapma, aşağıda) |
| mailpit | `axllent/mailpit:v1.34.0` | Docker Hub sayfasında listelenen en yeni sürüm (sapma, aşağıda) |

Etiketler bu fazda yalnızca Docker Hub sayfalarında (ilk sayfa) görüldü; yerel çekme ve çalıştırma Bölüm B'dedir.

## Sapmalar

- **Görüntü kaynağı:** Prompt `quay.io` yolunu öngördü. Quay.io etiket sayfası doğrulanamadı; etiketler Docker Hub'da doğrulandı, bu yüzden Docker Hub yolları kullanıldı. Quay.io'daki eşdeğer etiketin varlığı kanıtlanmadı.
- **mailpit kimliği:** Posta rolü tanımlı bir sunucu yok. Prompt'a uyarak `SGAI-WEB01` kullanıldı; bu, gerçek bir web rolüne ait değildir ve yalnızca bir laboratuvar kimliğidir.
- **Alarm `runbook` alanı:** İlgili depo içi belge yok; `NOT_DEFINED`.

## Alarm süreleri ilişkisi

Tespit süresi kabaca `for` (15 sn) + en fazla `scrape_interval` (5 sn) + değerlendirme aralığı (5 sn) kadardır. Bildirim süresi buna ek olarak `group_wait` (5 sn) ve SMTP gecikmesini içerir. Çözülme bildirimi `resolved` durumu ve `group_interval` (10 sn) ile gelir. Bunlar laboratuvar ölçümleridir; hedef değildir.

## Metrik adları

`pg_up` ve `pg_stat_activity_count` adları prompt'tan alınmıştır; Bölüm B'de exporter `/metrics` çıktısından doğrulanacak ve gerekirse düzeltilecektir. Bu fazda doğrulanmadılar.

## Sınırlar

- Mailpit gerçek bir posta sunucusu değildir; TLS yoktur (`smtp_require_tls: false`).
- Tek PostgreSQL örneği; yedek veya yüksek erişilebilirlik yok.
- Veriler sentetik; gerçek kullanıcı, gerçek e-posta adresi veya gerçek ağ yok (`*@ad.serumayged.test` kurgusal).
- Bu laboratuvar yerel çalışmadır; `LAB_VERIFIED` durumu `RUNTIME_VERIFIED` veya `DEPLOYED` değildir.
