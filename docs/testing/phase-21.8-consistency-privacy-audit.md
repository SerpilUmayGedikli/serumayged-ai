# Faz 21.8 - Mimari Tutarlılık ve Public Repository Hazırlık Denetimi

**Tarih:** 2026-11-09 · **Yöntem:** yalnızca repository dosyaları ve Git metadata'sı incelendi; yalnızca düşük riskli, kanıtlı dokümantasyon düzeltmeleri yapıldı · **Başlangıç:** `HEAD` = `6084448`, çalışma ağacı temiz, remote yok
> **Güncelleme (2026-11-16):** F1-F5 ve F10-F12 bulguları ADR-P21-001...009 ile karara bağlandı ve uygulandı (`architecture/architecture-decisions/architecture-decision-register.md`, bölüm 12); aşağıdaki "AÇIK" ifadeleri bu kaydın yazıldığı günü anlatır. Faz 21.8 ve 21.9 değişiklikleri sonradan commit edildi; güncel durum için `docs/project/project-status.md` ve `docs/project/public-repository-readiness.md` esas alınır.

Bu faz commit, `git add`, push, remote ekleme, geçmiş değişikliği, dosya silme veya servis/kaynak kod değişikliği içermez. Docker, WSL, Windows ayarları ve Supabase/fitlog'a dokunulmadı.

## 1. Faz 21.8 genel sonuç

| Konu | Sonuç |
|---|---|
| Mimari tutarlılık | Temel yapı tutarlı: `10.30.0.0/16`, 9 VLAN, DNS/IP planı, domain, NetBIOS, Docker ağ adları (37 otomatik kontrol PASS). 6 kanıtlı küçük çelişki düzeltildi; 9 çelişki **karar gerektirdiği için açık bırakıldı**. |
| Dokümantasyon | README ve merkezi durum belgeleri güncellendi; eski "uncommitted" ifadeleri düzeltildi; hiçbir servis `DEPLOYED` değil. |
| Gizlilik | Gizli bilgi, mutlak yol, e-posta, telefon, token yok. İki yerde yerel kimlik bilgisi (WSL kullanıcı adı, bilgisayar adı; değerler 2026-12-01'de REL-04 kararıyla bu belgeden de maskelendi) ve commit metadata'sında ad + GitHub noreply adresi var; kullanıcı kararı gerektiriyor. |
| Testler | İstenen 6 test ve tüm diğer testler PASS (çalışma ağacında). |
| Git | Hiçbir commit/stage yapılmadı; 14 dosya değiştirildi (tracker dahil), 1 dosya oluşturuldu (bu rapor). |
| Public paylaşım | **Henüz hazır değil:** lisans yok, birkaç karar açık (aşağıda). Teknik olarak engelleyici gizli bilgi yok. |

## 2. Mimari tutarlılık bulguları

Önem derecesi: CRITICAL / HIGH / MEDIUM / LOW / INFORMATIONAL. Kanıt olmadan mimari değişiklik yapılmadı.

| ID | Önem | Bulgu | Kanıt | Durum |
|---|---|---|---|---|
| F1 | MEDIUM | BKP01 adresi: planda `10.30.80.10` Backup bölgesinin statik adresi olarak ayrılmış, ama hiçbir yerde BKP01'e atanmamış; `backup-architecture.md` "IP/DNS NOT_DEFINED" diyor; DNS kaydı yok; `validate_backup_plan.py` `NOT_DEFINED` ifadesini zorunlu kılıyor | `network/config/network-plan.json`, `architecture/backup-architecture.md` | **AÇIK** (karar gerekli; değiştirilmedi) |
| F2 | MEDIUM | Yedekleme aracı için tek karar yok: `backup/README.md` "Restic birincil aday"; `server-inventory.md` "PBS or Linux"; `technology-stack.md` "Restic/Borg"; `project-status.md` "Restic/Borg, PBS/ZFS/NFS"; FW-004 `8007` portu PBS'e özgü | ilgili dosyalar | **AÇIK** |
| F3 | MEDIUM | Güvenlik duvarı: FW-003 yalnızca AI & Research (VLAN 40) -> DB (5432); oysa SGAI-AI01/MLO01 Server VLAN 20'de (`.13`/`.14`). AI01/MLO01 -> DB01, MON01 -> DB01 (exporter), Corporate -> DC01 (DNS/Kerberos/LDAP) akışları kural setinde yok | `network-plan.json` `firewall_rules`, `database-architecture.md` | **AÇIK** |
| F4 | MEDIUM | Dokümanlar WEB01/AI01/MLO01 -> DB01 akışı anlatıyor; Compose'ta DB tek bir `internal` ağda ve istemci yolu yok | `docker/compose/database/docker-compose.yml` | **AÇIK** (denetim A3) |
| F5 | MEDIUM | K8S01 kaynak profili: `logical-vms.yaml` 4 vCPU / 8192 MiB / 60 GiB; envanter ve Kubernetes belgesi 2 vCPU / 2-4 GB; `resource-quota.yaml` 4 GiB limit. 8 GiB, ~7.6 GiB Docker bütçesini aşar | ilgili dosyalar | **AÇIK** |
| F6 | MEDIUM | Sanallaştırma: "ayrı VM host: Proxmox VE veya Hyper-V" satırı mevcut Windows 11 **Home** ile (Hyper-V ana makine rolü yok) açıkça ilişkilendirilmemişti | ölçülen `EditionID` `CoreSingleLanguage` | Not **eklendi** (`virtualization-architecture.md`); hipervizör kararı **AÇIK** |
| F7 | LOW | `dns-design.md`'de `sgai-mlo01` (`10.30.20.14`) kaydı eksikti; kanonik JSON'da var | `network-plan.json` | **DÜZELTİLDİ** |
| F8 | LOW | `server-inventory.md`: WEB01 bölgesi "Lab services"; ağ planı, `web-server-architecture.md` ve `project-status.md` DMZ VLAN 60 / `10.30.60.10` diyor | 3 belge + JSON | **DÜZELTİLDİ** |
| F9 | LOW | `network-architecture.md` diyagramı Guest VLAN 70'i göstermiyordu (tabloda ve IP planında var) | `ip-addressing-plan.md` | **DÜZELTİLDİ** |
| F10 | LOW | AI01/MLO01 bölge adlandırması: envanter "AI compute"/"AI/MLOps"; ağ planı Server VLAN 20; AI Research VLAN 40 yalnızca istemciler | envanter vs JSON | AÇIK (adlandırma) |
| F11 | LOW | `SGAI-SEC01` ve `SGAI-AUTO01` mantıksal kimlikleri 11 sunucunun dışında; AUTO01 envanterde yok | `final-enterprise-architecture.md`, `automation-architecture.md` | AÇIK |
| F12 | LOW | Nginx adları (`web/app/api/health.ad...`) için DNS kaydı yok; planda `sgai-web01...` var | `web.conf` vs `network-plan.json` | AÇIK (denetim A4) |
| F13 | INFORMATIONAL | Tutarlı doğrulananlar: aşağıdaki bölümler | | PASS |

## 3. Network ve IP denetimi

- `10.30.0.0/16` korunuyor; 9 bölge (VLAN 10-90) IP planı, VLAN tasarımı ve `network-plan.json`'da aynı CIDR/VLAN/ağ geçidi değerleriyle tutarlı; tüm bölgeler `/16` içinde (PASS).
- Sunucu adresleri tutarlı: DC01 `.10`, LNX01 `.11`, MON01 `.12`, AI01 `.13`, MLO01 `.14` (VLAN 20); DB01 `10.30.50.10`; WEB01 `10.30.60.10`. `project-status.md`, mimari belgeler, kimlik planı (DC01) ve portal aynı değerleri kullanıyor (PASS).
- NET01, CLD01, K8S01 için adres/DNS yok (tasarım gereği; bkz. F12 benzeri boşluk), BKP01 için F1.
- Docker ağ adları `sgai_web_net`, `sgai_db_net`, `sgai_mon_net`: belgelerdeki adlar Compose tanımlarıyla birebir aynı; hiçbir belge bu ağların oluşturulduğunu iddia etmiyor (PASS).
- Servisler arası iletişim: bkz. F3, F4. Docker ağları (`internal`) ile VLAN akışları farklı katmanlardır; belgeler bunu bazen birbirine karıştırıyor (F4).
- Guest VLAN eksik diyagram: F9 (düzeltildi). Yeni çelişki yok.

## 4. DNS ve domain denetimi

- `ad.serumayged.test` her yerde aynı; NetBIOS `SERUMAYGED` kimlik planı, doğrulayıcı ve belgelerde aynı (PASS).
- `.local` hiçbir yerde kullanılmıyor; `dns-design.md` bunu bilinçli olarak belirtiyor (PASS).
- DNS kayıtları (`dns-design.md`) ve JSON artık aynı 7 kaydı içeriyor (F7 düzeltmesiyle). Eksik: NET01, BKP01, CLD01, K8S01 (F1/F12 notları); Nginx adları için kayıt yok (F12).
- Sunucu adları ile DNS adları çelişmiyor (`sgai-<ad>.ad.serumayged.test` kalıbı).

## 5. Backup/DR denetimi

- Tek bir araç kararı yok (F2). Restic yalnızca "birincil aday"; `pg_dump`/`pg_restore` PostgreSQL için ayrı ve tutarlı biçimde tanımlı.
- Hedefler: depo, arşiv, anahtar, yedek veya restore **oluşturulmadı** (`backup/README.md`, Phase 21 envanteri `NOT_RUN`); gerçek ve planlanan kaynaklar karışmıyor (PASS).
- Başarılı restore iddiası yok: saklama politikası "NOT_DEFINED until restore test", DR planı restore testini gelecekteki kontrol olarak tanımlıyor (PASS).
- RPO/RTO ve gizli anahtar deposu `NOT_DEFINED`. BKP01 adresi: F1.

## 6. AI/MLOps denetimi

- Roller ayrık: SGAI-AI01 deney/çıkarım, SGAI-MLO01 metadata/registry (MLflow); kavramlar (deney izleme, registry, serving) `ai-ml-platform-architecture.md`, envanter ve readiness matrisinde tutarlı (PASS).
- PostgreSQL ilişkisi: AI01 yalnızca metadata, MLO01 deney metadata'sı için DB01'e bağlanır (mermaid); `PostgreSQL/filesystem later` ifadesi MLflow'un backend seçimini açık bırakır. Güvenlik duvarında bu akışlar yok (F3), Compose'ta istemci yolu yok (F4).
- Monitoring ilişkisi: AI/MLOps metrikleri planlı (`planned-scrape-targets.md`: `ai_demo` PLANNED); aktif hedef değil (PASS).
- Gerçekte yalnızca yerel sentetik demo çalıştırıldı; serving, MLflow ve model registry `NOT_RUN`/`NOT_READY`; portal ve README bunu aktif göstermiyor (PASS). `mlops/` ve `model-serving/` yalnızca `.gitkeep`.

## 7. Kubernetes ve sanallaştırma denetimi

- K8S01 profili tutarsız (F5); karar gerekiyor (öneri: 2 vCPU / 2-4 GB; 8 GiB değeri Docker bütçesini aşıyor).
- WSL2 hiçbir yerde VM host veya Proxmox host'u olarak sunulmuyor; `virtualization-architecture.md` "WSL2 VM host değildir" ve "WSL2 içine Proxmox kurulmaz" diyor (PASS).
- Proxmox/Hyper-V gereksinimi ile Windows 11 Home uyumsuzluğu belgeye not edildi (F6); alternatif (VirtualBox/QEMU) kararı yok.
- Kubernetes ve Proxmox gelecekteki ayrı aşamalar olarak tanımlı: kümeler ve hipervizör "kurulmadı/PLANNED" (PASS).

## 8. Public repository gizlilik bulguları

Gerçek bir gizli değer bulunmadı; aşağıda yalnızca dosya yolu ve risk türü verilmiştir. Hiçbir değer değiştirilmedi veya silinmedi.

| ID | Önem | Risk türü | Dosya / yer | Değerlendirme ve öneri |
|---|---|---|---|---|
| P1 | LOW | yerel bilgisayar adı | `operations/phase-21/environment-inventory/resource-snapshot.json` satır 6 | Salt okunur kaynak anlık görüntüsünde makinenin adı. Gizli değil ama kimlik bilgisi. `resource-monitor.py` her çalıştırmada `socket.gethostname()` yazıyor, yani yeni çıktılar da içerir. Öneri: aracı ve kanıt dosyasını maskeleme yönünde güncellemek (kaynak kod değişikliği; bu fazda yapılmadı). Commit geçmişinde zaten kayıtlı. |
| P2 | LOW | yerel kullanıcı adı | `docs/testing/phase-01-validation.md` satır 13 | Linux (WSL) kullanıcı adı ve UID. Mutlak yol içermiyor. Düşük risk; istenirse genelleştirilebilir. Geçmişte kayıtlı. |
| P3 | INFORMATIONAL | commit metadata | 8 commit | Yazar ve committer adı "Serpil Umay"; e-posta GitHub noreply adresi (içinde sayısal kullanıcı kimliği ve GitHub kullanıcı adı). Push edilince herkese açık olur. Noreply adresi gizlilik açısından doğru tercih; ad görünmesini istemiyorsanız commit'lerden önce `git config user.name` değiştirilmeli (mevcut geçmiş değiştirilmedi). |
| P4 | INFORMATIONAL | Co-Authored-By satırları | 8 commit | 7 adet `Claude Sonnet 5.5`, 1 adet `Claude Opus 5.5` (`noreply@anthropic.com`). Public depoda GitHub'da yardımcı yazar olarak görünebilir; model adı commit'ler arasında tutarsız. Otomatik değiştirilmedi; kullanıcı kararı. |
| P5 | INFORMATIONAL | diğer yerel proje adları | 20 dosya | "Supabase/fitlog" adları geçiyor (yalnızca korunan kaynak notu; veri yok). Yayın öncesi "mevcut SERUMAYGED dışı kaynaklar" gibi genel bir ifadeye çevrilebilir. |
| P6 | LOW | lisans / meta dosyalar | depo kökü | `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md` yok. Lisanssız public depo başkalarına yeniden kullanım hakkı vermez. Lisans seçimi hukuki/kişisel karar; oluşturulmadı. |
| P7 | INFORMATIONAL | meta/yerel araç dosyası | `.claude/launch.json` | Yerel önizleme tanımı (loopback, göreli yol); gizli değil. Public depoda gereksizse kaldırılması düşünülebilir (dosya silinmedi). |
| P8 | INFORMATIONAL | özel ağ adresi | `docs/testing/phase-02-validation.md` | `192.168.65.254` Docker Desktop iç ağ geçidi (RFC1918); `10.30.x.x` kurgusal. Gerçek/halka açık IP yok. |

Temiz çıkan taramalar: mutlak Windows/WSL/kullanıcı dizin yolları (0), e-posta adresleri (0), telefon numaraları (0), API anahtarı/token/parola/özel anahtar desenleri (0; 490 dosya), takip edilen `.env` veya anahtar dosyası (0), uzun karma/token benzeri dizgiler (0), gerçek parola içeren `.env.example` (0). Gerçek `.env` dosyaları Git tarafından ignore ediliyor.
Geçmiş notu: WSL kullanıcı adı ve bilgisayar adı geçmiş commit'lerde bulunduğundan, dosyaları bugün düzenlemek geçmişten kaldırmaz. Gizlilik önemliyse seçenekler: kabul etmek, ya da yayın için temiz bir geçmişle yeni repo başlatmak (ayrı bir karar; bu fazda yapılmadı).

## 9. Dokümantasyon düzeltmeleri (yapılanlar)

| Dosya | Düzeltme |
|---|---|
| `README.md` | "Phases 00-20" ifadesi Faz 21'i içerecek şekilde güncellendi; "junior seviyesinde portföy projesi" ve "mantıksal sunucular VM değildir" açıklaması; etiket sözlüğü (DESIGNED/STATICALLY_VALIDATED/READY_FOR_REVIEW/BLOCKED_RESOURCE_LIMIT/NOT_RUN/DEPLOYED); statik doğrulama ile çalışma zamanı doğrulaması ayrıldı; depo haritasına `monitoring/`, `backup/`, `automation/`, `tests/` ve portal eklendi. Başlık, slogan ve klasör yapısı korundu. |
| `docs/project/project-status.md` (merkezi durum) | Faz 21 satırı; "runtime implementation is not in progress" ifadesi düzeltildi; 11 sunucu için tek **güncel durum tablosu** (yapılandırma, dağıtım kapısı, çalışma zamanı kanıtı, DEPLOYED=hayır); eski yol haritası "historical" olarak işaretlendi |
| `docs/project/final-project-status.md` | Faz 21 durumu; "model training yok" ifadesi gerçeğe uygun hale getirildi (tek sentetik yerel demo) |
| `docs/project/final-audit-report.md`, `deployment-readiness-matrix.md`, `master-execution-tracker.md` | C1/H1/H2/H3 için eski "uncommitted/pending commit" ifadeleri commit'lere göre güncellendi; 21.8 satırı eklendi |
| `docs/testing/phase-21.5-remediation-validation.md`, `docs/operations/phase-21-frontend-implementation.md`, `docs/operations/phase-21-predeployment-audit.md` | Tarihsel ifadelere "bu kayıt o tarihteki durumu anlatır" notu |
| `docs/web-ui-design.md` | Eski açılış sayfası belgesi "historical/superseded" olarak işaretlendi |
| `architecture/dns-design.md`, `server-inventory.md`, `network-architecture.md`, `virtualization-architecture.md` | F7, F8, F9, F6 (yukarıda) |

Bilerek **değiştirilmeyenler**: IP planı, `network-plan.json`, tüm Compose/konfigürasyon/kaynak kod ve testler, backup/K8s/hipervizör kararları, BKP01 adresi, kullanıcı adı/bilgisayar adı geçen dosyalar, commit geçmişi, tarihli test kayıtları (eski sonuçlar tarihsel kayıt olarak kalır).

## 10. Test sonuçları

| Kontrol | Durum |
|---|---|
| `tests/final_validation.py` | PASS |
| `tests/phase_21/test_repo_integrity.py` | PASS |
| `tests/phase_21/test_nginx_healthcheck.py` | PASS (statik; Nginx çalıştırılmadı) |
| `tests/phase_21/test_frontend.py` | PASS |
| `tests/phase_21/test_operational.py` | PASS |
| `tests/phase_21/test_db_monitoring_config.py` | PASS (statik; Docker/PostgreSQL/Prometheus/Grafana/Loki çalıştırılmadı) |
| `test_frontend_a11y.py`, Faz 04-10 testleri, ağ planı testi (toplam 16 dosya) | PASS |
| 6 doğrulayıcı (ağ, kimlik, yedek, monitoring, güvenlik, veritabanı) | PASS (`VALID`) |
| `git diff --check` | PASS |
| Git durum kontrolü (staged yok, yalnızca dokümantasyon değişiklikleri) | PASS |
| Markdown bağlantı kontrolü, 354 dosya (offline) | PASS (0 kırık) |
| Mutlak kişisel yol taraması | PASS (0) |
| Secret/e-posta/telefon taraması (490 dosya) | PASS (0) |
| Mimari/isim tutarlılık betiği (DNS, IP, VLAN, Docker ağları, durum etiketleri) | PASS 37 · 1 yanlış pozitif (tablo başlığındaki "DEPLOYED" sözcüğü) · 1 AÇIK (BKP01 adresi) |
| Gerçek `git clone` doğrulaması | NOT_RUN (commit atılmadığı için; değişiklikler henüz commit edilmedi) |
| Docker/konteyner/Nginx/PostgreSQL/monitoring çalışma zamanı testleri | NOT_RUN |

## 11. Değiştirilen dosyalar

**Değiştirilen (14):** `README.md`, `architecture/dns-design.md`, `architecture/network-architecture.md`, `architecture/server-inventory.md`, `architecture/virtualization-architecture.md`, `docs/operations/phase-21-frontend-implementation.md`, `docs/operations/phase-21-predeployment-audit.md`, `docs/project/deployment-readiness-matrix.md`, `docs/project/final-audit-report.md`, `docs/project/final-project-status.md`, `docs/project/master-execution-tracker.md`, `docs/project/project-status.md`, `docs/testing/phase-21.5-remediation-validation.md`, `docs/web-ui-design.md`. **Oluşturulan (1):** `docs/testing/phase-21.8-consistency-privacy-audit.md` (bu rapor).
**Değiştirilmeyen:** tüm kaynak kod, testler, Compose ve yapılandırma dosyaları, `network/config/network-plan.json`, `.gitignore`, iş akışları ve commit geçmişi.

## 12. Açık kalan riskler

F1-F5, F10-F12 (mimari kararlar); P1-P8 (yayın öncesi kararlar); H4 (RAM ve Docker motoru; son ölçüm 768 MiB, güncel değil); Loki yapılandırması doğrulanmadı; Grafana/Prometheus erişim yolu yok; PostgreSQL non-root başlangıcı, healthcheck'ler ve tüm servisler çalışma zamanında doğrulanmadı; CI (GitHub Actions) hiç çalışmadı (remote yok) ve yalnızca `final_validation.py` ile Faz 09 testini içeriyor; mevcut testler çoğunlukla statik/string tabanlı (çapraz belge tutarlılığı yalnızca bu denetimin geçici betiğiyle kontrol edildi).

## 13. Deployment öncesi gereksinimler

Taze, salt okunur kaynak ölçümü; kullanıcının Docker Desktop'ı başlatması; her servis için açık onay (imaj çekme, ağ, volume, konteyner, port); yerel, Git dışı `.env` dosyaları; yedekleme/restore planı (DB için); sırayla tek servis, başlangıç adayı SGAI-WEB01 (Host başlığı gereksinimi: `web/nginx/README.md`); runtime'da doğrulanması gereken NOT_RUN listesi `docs/testing/phase-21.7-db-monitoring-validation.md` bölüm 10'da.

## 14. Git durumu

Başlangıç: `git status --short` boş, `git log -5`: `6084448`, `844762d`, `27514b2`, `151d4dd`, `e020320`; remote yok; takip edilen 490 dosya. Bu faz **commit, stage, push, remote veya geçmiş değişikliği yapmadı**. Sonuç: 14 dosya ` M` (değiştirilmiş, `master-execution-tracker.md` dahil) + bu rapor `??`; `git diff --stat`: 14 dosya, 63 ekleme, 16 silme; `git diff --check` temiz.

## 15. Önerilen Faz 21.9

1. **Karar paketi (belge çalışması, kod yok):** F1-F5/F10-F12 için kısa mimari karar kayıtları: BKP01 adresi, yedek aracı (öneri: Restic; FW-004'teki 8007 yalnızca PBS seçilirse), K8S01 profili (öneri: 2 vCPU / 2-4 GB), hipervizör seçeneği, AI01/MLO01 bölgesi ve güvenlik duvarı akışları, 11+2 kimlik sayımı.
2. **Yayın hazırlığı:** lisans seçimi; P1-P5 için karar (maskeleme, ad/bilgisayar adı, Co-Authored-By politikası, yeni geçmiş seçeneği); `resource-monitor.py` çıktısında bilgisayar adı maskeleme (kaynak kod değişikliği olarak ayrı onayla).
3. **Test güçlendirme:** bu denetimin tutarlılık betiğini repo testine dönüştürmek (DNS/IP/VLAN/Docker ağ adları/durum etiketleri) ve CI'ya eklemek.
4. Commit'ten sonra gerçek `git clone` doğrulaması. Dağıtım, kaynak ölçümü ve onay olmadan başlamaz.

Sonraki faza otomatik geçilmez.
