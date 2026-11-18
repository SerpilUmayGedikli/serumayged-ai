# net01-vpn: SGAI-NET01 VPN + güvenlik duvarı laboratuvarı

Bu laboratuvar ilk mimarinin Modül 3 gereksinimini küçük ölçekte kanıtlamayı hedefler: "Uzaktan çalışan AI mühendisi, PostgreSQL'e doğrudan internetten değil, VPN ve yetkili ağ kuralları üzerinden erişecek."

SGAI-NET01 kimliği `PLANNED` / `BLOCKED_DEPENDENCY` durumundadır: OPNsense VM'i bu makinede çalıştırılamaz. Bu laboratuvar aynı kavramları Linux araçlarıyla gösterir: WireGuard tüneli, nftables ile varsayılan red, en az ayrıcalık ve erişim iptali. OPNsense/pfSense tasarımı `DESIGNED` olarak kalır; bu laboratuvar onun yerine geçmez.

## Topoloji

```
remote (x-sgai-role: external-client) ──wan 198.18.10.0/24──> gw (SGAI-NET01: WireGuard + nftables) ──srv 198.18.20.0/24──> db (SGAI-DB01, 198.18.20.10:5432)
                                                                                                  └──────────────────────────> web (SGAI-WEB01, 198.18.20.20:8080)
WireGuard tüneli: 10.200.0.0/24 (gw 10.200.0.1, remote 10.200.0.2) — ağ değil, wg0 arayüzü.
```

- `remote`: yalnızca WAN'da; srv ağında arayüzü yok.
- `gw`: iki ağda; WireGuard sunucusu ve nftables politikası.
- `db`: yalnızca srv'de; `ai_engineer_ro` rolü yalnızca `SELECT` yetkisiyle.
- `web`: VPN kullanıcısının erişmemesi gereken test hedefi.

## Alt ağ kaynağı ve çakışma kontrolü

- Kaynak: `network/config/network-plan.json` ve `architecture/ip-addressing-plan.md` (`10.30.0.0/16` içinde `10.30.10.0/24`, `10.30.20.0/24`, … `10.30.90.0/24`).
- Laboratuvar alt ağları `198.18.10.0/24` (wan), `198.18.20.0/24` (srv) ve `10.200.0.0/24` (tünel). Bunlar `10.30.0.0/16` ile ve birbiriyle çakışmaz.
- `198.18.0.0/15` RFC 2544 kıyaslama aralığıdır; gerçek ağ üzerinde kullanılmaz (laboratuvar ağları `internal: true`).

## Görüntüler

| Kullanım | Görüntü | Doğrulama |
| --- | --- | --- |
| Taban | `alpine:3.23.8` | Docker Hub `hub.docker.com/_/alpine/tags` sayfası (ilk sayfa); sayfada 3.23.8 listelendi |
| Laboratuvar aracı (gw, remote, web) | `sgai-lab/net01-vpn-tools:3a78b1c4a975` | Yerel imaj; etiket `Dockerfile` SHA-256 ilk 12 karakteri; `run.ps1` eşleşmeyi doğrular |
| db | `postgres:16.6-alpine` | `docker/compose/database/docker-compose.yml` ile aynı etiket |

Dockerfile yalnızca `wireguard-tools`, `nftables`, `iproute2`, `postgresql16-client` ve `busybox-extras` paketlerini kurar. Paket adları Alpine için varsayılan kabul edildi; Bölüm B'de `apk` hatası olursa düzeltilip raporlanacak.

## Bu fazda yapılmayanlar

- Hiçbir `docker run`, `docker build`, `docker pull`, `up`, `start` veya `stop` çalıştırılmadı.
- WireGuard çekirdek kontrolü (`ip link add ... type wireguard`) Bölüm B'dedir; yerel çekirdek desteği bu fazda doğrulanmadı.
- `nft -c -f gw/nftables.nft` denetimi laboratuvar imajı gerektirdiğinden Bölüm B'dedir.
- Compose doğrulaması yalnızca `docker compose config --quiet` ile yapılır (geçici boş env dosyaları).

## Anahtarlar

Depoda hiçbir anahtar yok. `gw/wg0.conf.tmpl` ve `remote/wg0.conf.tmpl` yalnızca `__..._KEY__` yer tutucuları içerir. `run.ps1` anahtarları `wg genkey`/`wg pubkey` ile çalışma anında üretir ve `${SGAI_LAB_SECRET_DIR}` altına yazar; ekrana yazdırmaz.

## nftables özeti

- `forward`: `policy drop`; kurulmuş bağlantılar; `wg0`'dan yalnızca `10.200.0.0/24` → `198.18.20.10:5432/tcp`; geri kalanı sayaçlı log (`SGAI-FWD-DROP`) ve drop.
- `input`: `policy drop`; `lo`; kurulmuş bağlantılar; yalnızca WAN adresine (`198.18.10.2`) `udp 51820`; geri kalanı sayaçlı drop.
- `postrouting`: tünelden srv ağına `masquerade`.

## Senaryolar (Bölüm B)

N1 el sıkışma, N2 VPN üzerinden DB (salt okunur), N3 yazma reddi, N4 web engeli, N5 tünel kapalıyken doğrudan erişim engeli, N6 remote'un srv arayüzü yok, N7 sayaç > 0, N8 günlük (okunamazsa `INDIRECT`), N9 peer iptali, N10 iptal sonrası erişim yok, N11 peer geri ekleme.

N9–N10, 21.30'daki işten ayrılma ilkesinin ağ katmanındaki karşılığıdır.

## Sınırlar

- Laboratuvar: gerçek internet çıkışı yok (`internal: true` ağlar); build hariç.
- Tek gw, tek remote; yüksek erişilebilirlik yok.
- Kalıcı yapılandırma yok; anahtarlar çalışma anında üretilir ve temizlikte silinir.
- `privileged: true` ve `SYS_MODULE` kullanılmaz; `remote` ve `gw` yalnızca `NET_ADMIN` yetkisiyle çalışır.
- `LAB_VERIFIED` durumu `RUNTIME_VERIFIED` veya `DEPLOYED` değildir.
