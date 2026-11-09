# Faz 11 — Compute Resource Management

## Amaç ve neden gerekli

Kısıtlı laboratuvar donanımında CPU, RAM, disk ve GPU çakışmalarını önlemek için profile dayalı kapasite yönetimi kullanılır.

| Profil | CPU | RAM | Disk | Eşzamanlılık | Durum |
|---|---:|---:|---:|---|---|
| temel altyapı | 2 vCPU | 4 GB | 40 GB | izleme veya küçük servis | PLANNED |
| veri/DB laboratuvarı | 4 vCPU | 6 GB | 80 GB | tek başına | PLANNED |
| Kubernetes küçük lab | 4 vCPU | 8 GB | 60 GB | diğer ağır profiller kapalı | PLANNED |
| AI denemesi | 4 vCPU | 8 GB | 30 GB | tek kısa iş, 4 GB VRAM sınırı | PLANNED |

Host için en az 4 GB RAM ve %20 disk boşluğu ayrılır. Bu değerler gerçek tahsis değildir; uygulama öncesi ölçüm ve onay gerekir.
