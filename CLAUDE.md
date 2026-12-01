# CLAUDE.md — SERUMAYGED AI Technologies: Proje Mimarisi ve Çalışma Kuralları

Bu dosya, bu depoda çalışan her agent için bağlayıcı referanstır. Kullanıcı "mimariye göre" dediğinde önce bu dosyayı oku, sonra işe başla. Mevcut durum için her zaman `docs/project/master-execution-tracker.md` ve `docs/project/project-status.md` esastır; bu dosya mimari niyeti ve kuralları verir, mevcut durumu değil.

## 1. Kimlik

- **Şirket:** SERUMAYGED AI Technologies (kurgusal). Kısaltma: SG AI.
- **Proje sahibi:** Serpil Umay Gedikli.
- **Merkez (kurgusal):** Ankara, Türkiye. Şirket modeli: 30 çalışan.
- **Slogan:** *Intelligence Beyond Boundaries* (Sınırların Ötesinde Zekâ).
- **Amaç:** Tek bir kısıtlı Windows 11 bilgisayarda çalışan, açık kaynaklı, belgelenmiş ve güvenlik öncelikli kurumsal altyapı + AI laboratuvarı. Bu bir eğitim ve portföy projesidir; üretim sistemi değildir.
- **Felsefe:** Open Source First, Security First, Automation First.
- **Alan adları:** İç test alanı `ad.serumayged.test`. `.local` kullanılmaz. Genel alan adı önerileri (`docs.serumayged.ai` vb.) yalnızca uygunluk kontrolünden sonra kullanılır.
- **Yasal/etik sınır:** Hiçbir belgede gerçek bir üretim dağıtımı, sertifika veya gerçek kullanıcı verisi iddia edilmez.

## 2. Donanım sınırı (her tasarım buna göre yapılır)

- CPU: Intel Core i7-12700H (14 çekirdek, 20 mantıksal işlemci)
- RAM: 16 GB (yaklaşık 15,7 GB kullanılabilir). Boş RAM ölçümü her ağır iş öncesi tekrarlanır.
- GPU: NVIDIA GeForce RTX 3050 Laptop, 4 GB VRAM. VRAM sınırsız varsayılmaz.
- Depolama: 1 TB SSD
- Host: Windows 11 Home (Hyper-V host rolü yok). Linux laboratuvarı: WSL2 Ubuntu 24.04.
- **Kurallar:**
  - Tüm sanal makinelerin aynı anda çalıştığı varsayılmaz. Konteyner tercih edilir; VM yalnızca işletim sistemi veya ağ izolasyonu gerektiğinde.
  - Yalnızca bir yüksek kaynaklı profil aynı anda çalışır (sıralı çalışma).
  - Her servisin bellek ihtiyacı belgelenir; `mem_limit` ve `cpus` tanımlanır.
  - Ağır hizmet kurulmadan önce boş RAM ölçülür ve eşik (genellikle 1536 MiB veya 2 GiB) kontrol edilir.
  - Windows host kararlılığı önceliklidir.
  - Proje dışı Docker kaynakları (örn. fitlog/Supabase konteynerleri) başlatılmaz, durdurulmaz, silinmez.
  - Docker Desktop'ı, WSL'i veya host'u açma/kapatma komutu agent tarafından çalıştırılmaz; bu kullanıcının işidir.

## 3. Sabit teknoloji yönü

Bu tablo, ADR ile değiştirilmedikçe geçerlidir.

| Katman | Teknoloji | Mevcut durum (özet) |
| --- | --- | --- |
| Host | Windows 11 | Kullanıcı makinesi |
| Linux lab | WSL2 Ubuntu | Toolkit statik/fixture; gerçek host runtime `NOT_RUN` |
| Sanallaştırma | Proxmox VE (ileri aşama) | Tasarım; bu donanımda çalıştırılamaz |
| Linux sunucular | Ubuntu Server / Debian | Tasarım |
| Windows sunucu | Windows Server Evaluation | Tasarım (`DESIGNED`) |
| Ağ güvenliği | OPNsense (tasarım), Linux nftables (laboratuvar) | OPNsense `DESIGNED`; nftables laboratuvarı planlı |
| VPN | WireGuard | Planlı laboratuvar (21.32) |
| Web | Nginx | Statik yapılandırma; WEB01 yetkilendirme bekliyor |
| Veritabanı | PostgreSQL 16 (MySQL gerekirse) | DB01 DR tatbikatı lab kanıtlı (`DRILL_PASS`) |
| Konteyner | Docker, Docker Compose | Compose dosyaları statik; laboratuvar runtime'ı kısmi |
| İzleme | Prometheus, Grafana, Loki, Alloy, Alertmanager | Loki ve Alloy/Grafana hattı kısmi runtime; Alertmanager planlı |
| Log toplama | Grafana Alloy (Promtail yerine, Promtail EOL) | Yapılandırma statik; pipeline kısmi |
| Kimlik | Samba AD (tasarım), OpenLDAP + FreeRADIUS (laboratuvar) | AD `DESIGNED`; laboratuvar planlı (21.30) |
| Yedekleme | Restic (birincil aday), pg_dump, Proxmox Backup Server (ileri) | ADR-P21-010/011 onaylandı (2026-12-01; yalnızca planlama, kurulum yok); DR tatbikatı lab kanıtı |
| E-posta | Postfix / Dovecot | `DESIGNED`; Mailpit yalnızca SMTP test alıcısıdır, gerçek posta sunucusu değildir |
| Orkestrasyon | k3s (K8S01, ileri aşama) | Tasarım |
| Kaynak kontrolü | Git, GitHub | Yerel depo; uzak depo yok, push yok |
| AI servisleri | FastAPI, Qdrant, Ollama / vLLM | Sentetik sklearn demo ve FastAPI handler testi dışında runtime yok |
| Ontoloji | rdflib, pyshacl (venv dışarıda) | `STATICALLY_VALIDATED`; 2 SHACL bulgusu baseline'da |

VMware yalnızca isteğe bağlı öğrenme konusu olarak ele alınır; ücretli lisans gerektiren bir bileşen varsayılan olarak eklenmez.

## 4. Sunucu kimlikleri ve isimlendirme

- Standart: `SGAI-ROL-NN` (iki haneli numara). Örnekler: `SGAI-LNX01`, `SGAI-DB01`, `SGAI-MON01`.
- 11 mantıksal sunucu: SGAI-LNX01, SGAI-WEB01, SGAI-DB01, SGAI-MON01, SGAI-DC01, SGAI-NET01, SGAI-BKP01, SGAI-AI01, SGAI-MLO01, SGAI-CLD01, SGAI-K8S01.
- 2 mantıksal rol (ADR-P21-008): SGAI-SEC01 (güvenlik yönetimi ve dokümantasyon, SOC değil), SGAI-AUTO01 (otomasyon kontrol düğümü, şimdilik SGAI-LNX01'in WSL2'sinde).
- **Mantıksal kimlik, çalışan sunucu anlamına gelmez.** "Planned" yalnızca tasarımda var demektir.
- Hostname, servis adı, dizin adı ve ortam değişkeni adları tutarlı olmalıdır.

## 5. Ağ planı (tek kaynak)

- Kurgusal ağ alanı: `10.30.0.0/16`. Bölgeler: Management, Server, Database, Application, Monitoring, Backup, User, DMZ.
- Tek bir yetkili IP envanteri vardır; modüller bağımsız IP planı üretmez. Değişiklik belgelenir.
- Bilinen değerler: Server VLAN 20 `10.30.20.0/24`; SGAI-MON01 planlı `10.30.20.12`; SGAI-BKP01 `10.30.80.10` (ADR-P21-004 kapsamı).
- Laboratuvar alt ağları (ör. Docker `sgai_lab_*` ağları) gerçek IP planıyla çakışmamalıdır; her laboratuvar kullandığı alt ağı belgeler.
- Segmentasyonun amacı: yönetim, sunucu, veritabanı ve kullanıcı trafiğini birbirinden ayırmak; en az ayrıcalık ve varsayılan red.
- Erişim kuralı: PostgreSQL gibi veritabanlarına yalnızca VPN üzerinden ve yetkili ağ kuralıyla erişilir; internete açık port yok.

## 6. Güvenlik ve veri kuralları

- Parola, token, özel anahtar, API anahtarı depoya yazılmaz. Gizli değerler çalışma anında geçici dizinde üretilir ve iş bitince silinir.
- `.env.example` yalnızca yer tutucu içerir.
- Gizli değer çıktıya, logâ veya rapora yazdırılmaz; yazdırılmışsa bulgu olarak raporlanır.
- Model ağırlıkları, üretim dökümleri, canlı telemetri, veri kümeleri (gerçek) Git'e girmez.
- Docker: `/var/run/docker.sock` mount edilmez; host portları yalnızca `127.0.0.1` ile yayımlanır; laboratuvar ağları `internal: true`.
- Konteynerler `privileged: true` ve `SYS_MODULE` ile çalışmaz. `NET_ADMIN` yalnızca belgelenmiş ağ laboratuvarlarında kullanılır.
- Görevde açık onay gerekmeyen hiçbir şey (dağıtım, tarama, uzak servis, kimlik değişikliği, yedek alma/geri yükleme) çalıştırılmaz.

## 7. Durum etiketleri (dürüstlük kuralı)

Bu etiketler dışında bir durum iddia edilmez. Bir sonuç görülmediyse yazılmaz.

| Etiket | Anlamı |
| --- | --- |
| `DESIGNED` / `PLANNED` | Yalnızca yazılı |
| `IMPLEMENTED` | Dosyalar üretildi, çalıştırılmadı |
| `STATICALLY_VALIDATED` | Offline testlerle kontrol edildi, çalıştırılmadı |
| `TESTED_WITH_FIXTURES` | Sabit örneklerle test edildi, gerçek sistemde değil |
| `LAB_VERIFIED` | Laboratuvarda çalıştırıldı, kanıt belgesi var |
| `RUNTIME_PARTIAL` / `PIPELINE_PARTIAL` / `LAB_PARTIAL` | Kısmi çalıştırma, eksikler açıkça yazılır |
| `RUNTIME_VERIFIED` | Gerçek hedefte çalıştırıldı |
| `DEPLOYED` | Çalışıyor ve kanıtlı (şu an hiçbir servis bu durumda değil) |
| `NOT_RUN` / `NOT_VERIFIED` / `BLOCKED` / `BLOCKED_RESOURCE_LIMIT` / `BLOCKED_DEPENDENCY` | Çalıştırılamadı veya doğrulanamadı; nedeni yazılır |

Ek kurallar:
- Laboratuvar sonucu, gerçek üretim veya kurumsal doğrulama değildir. Raporlarda bu ayrım korunur.
- "Çalışıyor" yazmak için test kanıtı gerekir. Test edilmemiş hizmet "çalışıyor" diye tanımlanmaz.
- Başarısız test sessizce atlanmaz; FAIL olarak raporlanır.

## 8. Agent çalışma kuralları

1. **Önce incele:** Git durumunu, HEAD'i, commit sayısını ve ilgili dosyaları oku. Kullanıcının çalışmasını bozma.
2. **Yalnızca istenen fazı uygula.** Sonraki faza kendiliğinden geçme.
3. **Kendi işin dışındaki dosyaları değiştirme.** Korumalı dosyalar aşağıdadır.
4. **Gereksiz bağımlılık ekleme.** Paket kurulumu yalnızca faz kapsamında ve açıkça izinliyse.
5. **Bash ve Python** otomasyon için tercih edilir; PowerShell Windows komutları için kullanılır. Hangi komutun Windows PowerShell'de, hangisinin Ubuntu'da çalışacağı belirtilir.
6. **Test yaz ve çalıştır.** Test edilemeyen şey "doğrulanmadı" diye raporlanır.
7. **Her önemli işte belge güncelle:** amaç, mimari, önkoşullar, değişen dosyalar, kurulum, yapılandırma, test komutları, beklenen sonuç, sık hatalar, sorun giderme, geri alma (rollback), kaynak tüketimi.
8. **Her faz sonunda rapor:** (1) ne uygulandı, (2) hangi dosyalar değişti, (3) hangi komutlar çalıştı, (4) hangi testler geçti, (5) hangileri başarısız veya doğrulanmadı, (6) kaynak ihtiyacı, (7) sonraki adım önerisi.
9. **Otomatik ilerleme yok.** Bir sonraki faz yalnızca kullanıcı açıkça isterse başlar.

### Git kuralları
- Yalnızca kullanıcı istediğinde commit atılır. Push, uzak depo oluşturma, `reset`, `checkout`, `stash`, `amend`, `rebase` yasaktır.
- `git add -A`, `git add .` ve `git commit -a` kullanılmaz; dosyalar tek tek eklenir.
- Commit mesajı formatı: `phase-XX.YY: <kısa açıklama>`, gövdede kısa özet.
- Commit trailer'ı, işi yapan modelle eşleşir (ör. `Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>`). Eski commit'lerin trailer'ı değiştirilmez.
- Commit sayısı ve HEAD beklentisi her faz başında kontrol edilir; uyuşmazlıkta durulur.

### Korumalı dosyalar (açık görev olmadan değiştirilmez)
- `monitoring/config/loki.yml`
- `monitoring/config/alloy/config.alloy` (alloy fazı dışında)
- `docker/compose/monitoring/docker-compose.yml`
- `operations/phase-21/service-registry.json` (yalnızca ilgili fazda)
- `architecture/ontology/sgai-core.ttl` ve `architecture/ontology/shapes/sgai-shapes.ttl`
- Mevcut testler (`tests/phase_21/test_loki_retention_config.py`, `test_web01_rollback_config.py` vb.)
- Tracker'daki mevcut satırlar: yalnızca yeni satır eklenir, eski satır değiştirilmez.
- Geçmiş belgeler (ör. 21.24 ADR ifadesi): kanıt olarak kalır, güncellenmez.

### Protokol ve kayıt kuralları
- Her faz tracker'a bir satır ekler; faz numarası ve durum etiketi açıkça yazılır.
- ADR durumu yalnızca şu değerlerden biriyle yazılır: PROPOSED, NEEDS_USER_APPROVAL, APPROVED, REJECTED, SUPERSEDED. `ACCEPTED` geçersizdir.
- Sahip (owner) onayı olmadan ADR `APPROVED` yapılmaz.
- Nihai karar kullanıcıya aittir; agent yalnızca önerir.

## 9. Mimari ilkeler

1. **Tutarlı kurumsal mimari:** Bağımsız öğreticiler değil. Her servisin rolü, hostname'i, ağ konumu, bağımlılıkları, güvenlik sınırı, izleme planı ve yedekleme stratejisi tanımlanır.
2. **Katman zinciri:** Kurumsal mimari → Linux/Windows → Ağ → Sanallaştırma → Docker → Kubernetes → Veritabanı → IAM → Güvenlik → İzleme → Yedekleme → Otomasyon → Bulut → Veri mühendisliği → AI/ML → MLOps → Operasyon portalı. Her bağlantı belge, örnek yapılandırma veya offline doğrulayıcı olarak temsil edilir; çalışan hizmet anlamına gelmez.
3. **Dağıtım ön koşulları:** Bireysel onay, sahip, kapasite kontrolü, değişiklik planı, geri alma, izleme, geri yükleme kanıtı.
4. **Yedek ilkesi:** Yedek, veriyle aynı konakta duruyorsa bağımsız yedek sayılmaz; bu sınır belgelenir.

## 10. Yol haritası (özet, sıralı)

Bu liste, mimarinin ilk taslağındaki aşama sırasıdır. Haftalık uygulama planı (12 hafta, her hafta yaklaşık 4 prompt, çıkış kriterleri ve onay kapıları) `docs/project/twelve-week-plan.md` dosyasındadır; plan değişirse önce o dosya güncellenir. Gerçek ilerleme tracker'da izlenir; burada tamamlanma iddiası yoktur.

0. Mimari iskelet ve envanter (tamamlandı, statik)
1. Linux sunucu simülasyonu (SGAI-LNX01 toolkit, fixture)
2. Kurumsal ağ planı (IP planı, VLAN, DNS, DHCP, firewall akışları)
3. Web (Nginx, TLS, reverse proxy, erişim logları)
4. Docker ve konteyner altyapısı (Compose, network, volume, healthcheck)
5. Veritabanı (PostgreSQL, yetkiler, yedek, geri yükleme, bağlantı güvenliği)
6. İzleme ve log (Prometheus, Grafana, Loki, Alloy, alarm zinciri)
7. Kimlik (Windows AD tasarımı; OpenLDAP + FreeRADIUS laboratuvarı)
8. VPN ve güvenlik (WireGuard, nftables, OPNsense tasarımı)
9. Depolama ve yedekleme (Restic/Borg, DR, geri dönüş testleri)
10. E-posta (Postfix/Dovecot tasarımı; Mailpit ile test)
11. Kubernetes ve DevOps (k3s, deployment, ingress, Git tabanlı dağıtım)
12. AI altyapısı (FastAPI, Qdrant, küçük LLM, model serving, GPU kaynak yönetimi)
13. ISO 27001 benzeri kurumsal güvenlik belgeleri (risk, varlık envanteri, erişim, olay yönetimi)
14. Entegrasyon ve final simülasyonu (tüm altyapı, arıza senaryoları, failover, yedek geri yükleme, final rapor)

Sıra sabit değil; bağımlılıklar ve kaynak durumu belirler. Faz numaraları (21.x) tracker'da ayrıca tutulur.

## 11. Repo yapısı (mevcut düzen esas alınır)

Bu depo, ilk taslaktaki `~/serumayged-ai` iskeletinden farklı olarak bugünkü dizinlerle çalışır. Yeni dosya, mevcut dizin düzenine uyar:

- `architecture/` (mimari, ADR register `architecture/architecture-decisions/`, ontoloji `architecture/ontology/`)
- `docs/project/` (tracker, durum, denetim, hazırlık matrisleri), `docs/testing/` (faz kanıtları), `docs/operations/` (işletim belgeleri)
- `docker/compose/`, `monitoring/`, `web/`, `database/`, `backup/`, `identity/`, `network/`, `security/`, `linux/SGAI-LNX01/`, `operations/phase-21/`
- `labs/` (laboratuvar standardı ve her laboratuvarın kendi dizini; standard `labs/README.md`)
- `tests/phase_21/` (offline testler)

Laboratuvar standardı (`labs/README.md`): her laboratuvar `labs/<lab-id>/` altında; proje adı `sgai-lab-<lab-id>`; kaynak adları `sgai_lab_<id>_` önekli; ağlar `internal: true`; kesin imaj etiketleri; host portu yalnızca `127.0.0.1`; `x-sgai-server` alanı zorunlu (istemci servisleri hariç); `mem_limit` ≤ 512m, `cpus` ≤ 0.5; temizlik yalnızca `docker compose ... down -v --remove-orphans` ile.

## 12. Çıktı ve dil

- Kullanıcıyla Türkçe konuşulur. Komut, dosya adı, kod ve teknik terimler orijinal biçimiyle kalır.
- Belgeler Türkçe yazılır; İngilizce yalnızca teknik bağlamda (ör. Compose açıklamaları, alarm metinleri) kullanılır.
- Kullanıcı açıkça istemedikçe yanıt dışında dosya veya artifact üretilmez. Kalıcı belge istendiğinde repo içinde ilgili dizine yazılır.
- Sonuçlar yalnızca gerçekleşmiş kanıta dayanarak anlatılır. Tahmin edilen sonuç yazılmaz.
