# Faz 11 — Virtualization Architecture

## Amaç

Bu belge, SGAI-CLD01 ile bütünleşen sanallaştırma kararlarını tanımlar. Bu bir tasarımdır; Proxmox VE, ESXi, Hyper-V, KVM, QEMU veya VirtualBox kurulumu yapılmamıştır.

## Katmanlar

| Katman | Tercih | Durum | Gerekçe |
|---|---|---|---|
| Yerel geliştirme | WSL2 | mevcut laboratuvar | Linux araçları için; VM host değildir |
| Ayrı VM host | Proxmox VE veya Hyper-V | PLANNED | izolasyon, snapshot, VLAN lab |
| Taşınabilir test | QEMU/KVM veya VirtualBox | PLANNED | küçük, geçici denemeler |
| Uyumluluk referansı | VMware ESXi | DOCUMENTED | kurumsal karşılaştırma, lisans/host doğrulaması gerekir |
| Ücretsiz uzak lab | SGAI-CLD01 | PLANNED | yalnızca onaylı ücretsiz kapasite varsa |

## Güvenlik ve kaynak sınırı

16 GB RAM üzerinde aynı anda yalnızca tek ağır profil seçilir. WSL2 içine Proxmox kurulmaz. GPU passthrough, IOMMU/BIOS, sürücü, ayrı host ve RTX 3050 4 GB VRAM doğrulaması gerektirir; bu nedenle **NOT_IMPLEMENTED** durumundadır.

## Yaşam döngüsü

`requested → approved → provisioned → hardened → monitored → backed-up → retired`.

Her geçiş değişiklik kaydı, sahibi, kaynak kotası ve geri dönüş planı gerektirir. Snapshot yedek değildir; uygulama-tutarlı yedek ve restore testi ayrı kontroldür.
