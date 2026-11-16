# Faz 11 — Virtualization Architecture

## Amaç

Bu belge, SGAI-CLD01 ile bütünleşen sanallaştırma kararlarını tanımlar. Bu bir tasarımdır; Proxmox VE, ESXi, Hyper-V, KVM, QEMU veya VirtualBox kurulumu yapılmamıştır.

## Katmanlar

| Katman | Tercih | Durum | Gerekçe |
|---|---|---|---|
| Yerel geliştirme | WSL2 | mevcut laboratuvar | Linux araçları için; VM host değildir |
| Ayrı VM host | **Seçilmedi** (ADR-P21-004): gerekirse önce VirtualBox değerlendirilir; Proxmox VE yalnızca ayrı donanımda; Hyper-V Windows 11 Home'da sunulmaz | PLANNED / NOT_DECIDED | izolasyon, snapshot, VLAN lab |
| Taşınabilir test | QEMU/KVM veya VirtualBox | PLANNED | küçük, geçici denemeler |
| Uyumluluk referansı | VMware ESXi | DOCUMENTED | kurumsal karşılaştırma, lisans/host doğrulaması gerekir |
| Ücretsiz uzak lab | SGAI-CLD01 | PLANNED | yalnızca onaylı ücretsiz kapasite varsa |

## Güvenlik ve kaynak sınırı

16 GB RAM üzerinde aynı anda yalnızca tek ağır profil seçilir. WSL2 içine Proxmox kurulmaz. GPU passthrough, IOMMU/BIOS, sürücü, ayrı host ve RTX 3050 4 GB VRAM doğrulaması gerektirir; bu nedenle **NOT_IMPLEMENTED** durumundadır.

## Yaşam döngüsü

`requested → approved → provisioned → hardened → monitored → backed-up → retired`.

**Not (Faz 21.8, ölçüm 2026-11-09):** mevcut ana makine Windows 11 **Home**'dur (`EditionID` `CoreSingleLanguage`). Microsoft'un sürüm belgelerine göre Hyper-V ana makine rolü Home sürümünde sunulmaz (bu makinede ayrıca denenmedi). Bu yüzden "ayrı VM host" satırı (Proxmox VE veya Hyper-V) bu bilgisayarın kendisi anlamına gelmez; ayrı bir ortam veya farklı bir sanallaştırma seçeneği gerektirir ve karar verilmemiştir. WSL2 bir VM host değildir.

Her geçiş değişiklik kaydı, sahibi, kaynak kotası ve geri dönüş planı gerektirir. Snapshot yedek değildir; uygulama-tutarlı yedek ve restore testi ayrı kontroldür.
