# SGAI laboratuvar standardı

Bu klasör, SGAI laboratuvarlarının ortak yapısını tanımlar. Her laboratuvar bu kurallara uyar ve `tests/phase_21/test_labs_standard.py` tarafından statik olarak denetlenir.

Laboratuvarlar yalnızca yerel, tek seferlik kanıt içindir. Bir laboratuvarın `LAB_VERIFIED` olması, `RUNTIME_VERIFIED` veya `DEPLOYED` anlamına gelmez.

## Kurallar

| Kural | Tanım |
| --- | --- |
| Dizin | Her laboratuvar `labs/<lab-id>/` altında. `lab-id` biçimi: `<sunucu-kısa-adı>-<konu>`, küçük harf (örn. `dc01-identity`). |
| Compose proje adı | `sgai-lab-<lab-id>` (Compose dosyasında üst düzey `name:`). |
| Kaynak adları | Tüm volume ve ağlar `sgai_lab_<lab_id_alt_çizgili>_` önekiyle başlar. |
| Ağlar | Tümü `internal: true`. İstisna gerekiyorsa laboratuvar README'sinde gerekçelendirilir. |
| Portlar | Varsayılan: host'a port yok. Gerekirse yalnızca `127.0.0.1:<port>:<port>`. |
| İmajlar | Kesin sürüm etiketi. `latest`, `stable`, `edge` veya etiketsiz imaj yok. |
| Gizli değerler | Depoda yok. `run.ps1` çalışma anında `$env:TEMP\sgai-lab\<lab-id>\` altına üretir; Compose'a `env_file: ${SGAI_LAB_SECRET_DIR}/<ad>.env` ile verilir; iş bitince silinir. |
| Sunucu eşlemesi | Her altyapı servisi `x-sgai-server: SGAI-XXX01` alanı taşır. |
| İstemci servisleri | Altyapı olmayan test istemcileri `x-sgai-role: external-client` taşır ve `x-sgai-server` taşımaz. |
| Kaynak limitleri | Her serviste `mem_limit` (en fazla 512m) ve `cpus` (en fazla 0.5). |
| Çalıştırma | `labs/<lab-id>/run.ps1 -Mode up\|test\|down\|all`. `all` = up → test → down; hata olsa bile down çalışır. |
| Temizlik | Yalnızca `docker compose -p sgai-lab-<lab-id> -f labs/<lab-id>/docker-compose.yml down -v --remove-orphans`. Bu, yalnızca bu laboratuvarın kendi volume'larını siler. Başka hiçbir silme komutu yok. |
| RAM eşiği | `up` öncesi en düşük boş RAM ≥ 1536 MiB (4 ölçüm). Değilse çalışmaz. |
| Sonuç | `test` modu her senaryo için `PASS`/`FAIL` satırı yazar ve sonunda özet verir. Çıkış kodu: tümü PASS ise 0, değilse 1. |
| Durum etiketi | Laboratuvar sonuçları `LAB_VERIFIED` olarak etiketlenir; `RUNTIME_VERIFIED` veya `DEPLOYED` değildir. |

## Laboratuvar listesi

| Lab ID | Sunucu | Konu | Durum |
| --- | --- | --- | --- |
| `dc01-identity` | SGAI-DC01 | OpenLDAP (dizin) + FreeRADIUS (merkezi kimlik doğrulama), grup tabanlı VPN yetkisi, işten ayrılma süreci | Bölüm A statik; Bölüm B bekliyor |
| `mon01-alerting` | SGAI-MON01 | PostgreSQL alarm zinciri: postgres-exporter, Prometheus kuralları, Alertmanager yönlendirme, Mailpit SMTP alıcısı | 21.31 Bölüm A statik; Bölüm B bekliyor (RAM kapısı) |
| `net01-vpn` | SGAI-NET01 | WireGuard tüneli + nftables varsayılan red; tünelden yalnızca PostgreSQL 5432; kısıtlı rol; peer iptali | 21.32 Bölüm A statik; Bölüm B bekliyor (RAM kapısı, WireGuard çekirdek kontrolü) |

## Ortak yardımcılar

`labs/_common/lab-common.ps1` ortak PowerShell fonksiyonlarını sağlar. Bu dosya, depo konumundan bağımsız çalışır ve sabit bir yol içermez.
