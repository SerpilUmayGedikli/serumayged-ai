# Faz 21.13 - Commit Sonrası Bütünlük, Kaynak Yeniden Ölçümü ve SGAI-WEB01 Deployment Karar Kapısı

**Tarih:** 2026-11-16 · **Ölçüm penceresi:** 19:50:13 - 19:50:41 (+03:00) · **Yöntem:** yalnızca salt okunur sorgular ve statik doğrulama
**Sonuç:** SGAI-WEB01 karar kapısı = **`BLOCKED_DEPENDENCY`** (Docker Desktop motoru çalışmıyor). Deployment yapılmadı.

> Sınırlar: Docker Desktop/Engine ve WSL başlatılmadı; `compose up/down/stop/rm/prune`, imaj çekme, konteyner/ağ/volume oluşturma yok; port açılmadı (8088 için bağlama denemesi bile yapılmadı); güvenlik duvarı, DNS, `.wslconfig`, paket, Git commit/push/remote yok; Supabase/fitlog kaynaklarına dokunulmadı; hiçbir ADR/REL kararı onaylanmadı.

## 1. Git durumu ve son commit

| Kontrol | Sonuç |
|---|---|
| HEAD | `49d422f4b46c16a50686704a9fe44038bc1b2f8d` |
| Dal / remote | `master` / yok |
| Çalışma ağacı (başlangıç) | temiz |
| Son üç commit | `45c0833`, `c1754ff`, `49d422f` (Faz 21.12) |
| Yazar/committer | tek kimlik; e-posta GitHub noreply adresi (1 farklı adres) |

Git bütünlüğü: **PASS**.

## 2. Commit sayısı ve Co-Authored-By bulguları

Gerçek commit sayısı: **14** (`git rev-list --count HEAD`). Her commit tam bir `Co-Authored-By` satırı taşıyor.

| Commit'ler | Co-Authored-By | Adet |
|---|---|---|
| Son üç commit (`45c0833`, `c1754ff`, `49d422f`; Faz 21.12) | Claude Fable 5.2 | 3 |
| `a3e28ff` ... `8430b74` (on commit) | Claude Sonnet 5.5 | 10 |
| `278d1e3` (ilk commit) | Claude Opus 5.5 | 1 |

Farklı model adı sayısı: **3**. **Tutarsızlık:** Faz 21.11 commit planında önerilen mesajlar "Claude Sonnet 5.5" satırını içeriyordu; Faz 21.12'de atılan üç commit "Claude Fable 5.2" taşıyor. Neden: satır, commit atıldığı anda oturumda etkin olan asistan modeli/atıf ayarını yansıtıyor ve bu ayar o commit'lerden önce değişmişti. Geçmiş **değiştirilmedi**, satırlar silinmedi; konu REL-03 (`NEEDS_USER_APPROVAL`) kapsamında açık duruyor.

## 3. Yayın belgelerindeki güncellik durumu

| Belge | Bulgu | İşlem |
|---|---|---|
| `docs/project/public-repository-readiness.md` | "11 commit; 10 Sonnet, 1 Opus", "Faz 21.9 son commit'inde 17 test", "Faz 21.10 başında temiz" ifadeleri eskimişti | Güncellendi: 14 commit; 10 Sonnet 5.5 / 3 Fable 5.2 / 1 Opus 5.5; `49d422f` gerçek klonunda 18 test + 6 doğrulayıcı; sayıların `git log`'dan okunması gerektiği notu |
| `README.md` | "local only (not published, no remote)" doğru; sayı içermiyor | Değişiklik gerekmedi |
| `docs/project/project-status.md` | Depo/yayın işaretçisi doğru; kaynak ölçümü 2026-11-09 tarihliydi | Yeni ölçüm ve kapı sonucu eklendi; etiketler yeniden atanmadı |
| `docs/project/master-execution-tracker.md` | 21.11/21.12 ve 21.13 satırları yoktu | Eklendi (21.13 satırı "uncommitted") |

Dal `master`, remote yok, yayın yapılmadı, `LICENSE` yok. REL-01 ... REL-07 hepsi `NEEDS_USER_APPROVAL`; REL-03 çözülmüş gibi gösterilmedi. Tarihsel raporlar değiştirilmedi.

## 4. Windows donanım envanteri

| Öğe | Değer |
|---|---|
| İşletim sistemi | Windows 11 **Home** Single Language, sürüm 10.0.26300 (26H2), `EditionID` `CoreSingleLanguage` |
| CPU | Intel Core i7-12700H, 14 çekirdek, 20 mantıksal işlemci (ölçümde ~%13 yük) |
| RAM | 16,074 MiB toplam |
| GPU | NVIDIA GeForce RTX 3050 Laptop, 4096 MiB VRAM (3962 MiB boş); Intel Iris Xe |
| Disk | tek NVMe SSD, C: 952.3 GiB, sağlık durumu "Healthy" |
| Sanallaştırma | "hypervisor present = True" (WSL2 için Windows altında bir hipervizör çalışıyor); bu, Home sürümünde Hyper-V **ana makine rolünün** var olduğu anlamına gelmez. Hyper-V kullanılabilir varsayılmadı. İsteğe bağlı özellik sorgusu yetki yükseltme gerektirdiği için **BLOCKED**; WMI'daki "VT firmware/SLAT = False" değerleri hipervizör çalışırken güvenilir gösterge değildir |

## 5. RAM ve disk ölçümü (2026-11-16 19:50, +03:00)

| Ölçüm | Değer | Kaynak |
|---|---|---|
| Kullanılabilir RAM | **2,640 MiB** | proje `resource-monitor.py` (önceki ölçümlerle aynı metrik) |
| Boş fiziksel bellek | 2,675 MiB (19:50:15), 2,611 MiB (19:50:18) | CIM, aynı pencere |
| Boş disk | **138,013 MiB** (134.8 GiB) | monitor + CIM |
| Önceki ölçümler | 460 MiB ve 768 MiB (2026-11-09) | güncel kabul edilmedi |

En çok bellek kullanan süreç grupları (yalnızca ad): asistan uygulaması, tarayıcı, sistem servisleri. Değerler açık uygulamalara göre dakikalar içinde değişir. Kayıt: `operations/phase-21/environment-inventory/phase-21.13-resource-snapshot.json` (mevcut şemanın alanları korunmuş, ek gözlemler eklenmiştir; bilgisayar adı REL-04 kararı beklendiği için **maskelendi**).

## 6. WSL durumu

WSL 2.4.13.0, çekirdek 5.15.167.4-1, varsayılan sürüm 2. Dağıtımlar: `Ubuntu`, `Ubuntu-24.04`, `docker-desktop` - üçü de **Stopped**. WSL VM süreci çalışmıyor; `.wslconfig` yok (okunmadı, oluşturulmadı). Hiçbir dağıtım başlatılmadı.

## 7. Docker Engine ve context durumu

| Kontrol | Sonuç |
|---|---|
| Docker CLI | 28.3.2 (API 1.51); Compose v2.39.1-desktop.1 |
| Context | `desktop-linux` (etkin), `default` |
| Engine | **erişilemiyor**: `dockerDesktopLinuxEngine` adlandırılmış kanalı yok; Docker Desktop çalışmıyor |
| `docker info`, `docker ps -a` | `NOT_RUN` (daemon kapalı; başlatılmadı) |
| Sunucu envanteri (konteyner/ağ/volume/imaj) | `NOT_RUN` |

Mimari karar korunuyor: tek Engine Docker Desktop'tır; WSL içine ikinci bir Engine kurulması önerilmez.

## 8. Port denetimi

| Port | Amaç | Dinleyen süreç |
|---|---|---|
| 8088 | SGAI-WEB01 adayı (host) | yok; `127.0.0.1:8088` bağlantı denemesi başarısız; Windows dışlanan port aralıklarında (13508; 50000-50059) değil |
| 8080 | Nginx konteyner iç portu | yok |
| 5432 / 9090 / 3000 / 3100 | PostgreSQL / Prometheus / Grafana / Loki | yok |
| 54321, 54322, 54323, 54324, 54327 | korunan Supabase/fitlog portları | yok (dokunulmadı) |

8088 şu an **kullanılabilir görünüyor** (dinleyen yok, ayrılmış aralıkta değil). Kesin kanıt ancak onaylı bir bağlama ile elde edilir; bu fazda port açılmadı. Not: Docker Desktop başlatıldığında mevcut başka konteynerler otomatik başlarsa tablo değişebilir; kontrol o anda tekrarlanmalı.

## 9. SGAI-WEB01 yapılandırma sonuçları

| # | Kontrol | Sonuç |
|---|---|---|
| 1 | Compose geçerli mi? | **VALID** (`docker compose config --quiet`, çıkış 0; yalnızca CLI) |
| 2 | Healthcheck doğru Host ile mi? | PASS (statik): `wget -q -O /dev/null --header "Host: health.ad.serumayged.test" http://127.0.0.1:8080/healthz`; `health.conf` bu host için `/healthz` -> 200 tanımlıyor |
| 3 | 8080 iç port / 8088 host eşlemesi | PASS: tüm `server` blokları `listen 8080`; yayın `8088 -> 8080` |
| 4 | Host binding | PASS: `host_ip: 127.0.0.1` |
| 5 | Statik dosyalar | PASS: `index.html`, `assets/site.css`, `assets/site.js`, `data/phase-21-status.json` mevcut ve Git'te takipli; sayfa yalnızca bu yolları referans alıyor |
| 6 | C1 ve H1 düzeltmeleri | PASS: kanıt JSON'u takipli; healthcheck Host başlığı yerinde; `test_repo_integrity` ve `test_nginx_healthcheck` PASS |
| 7 | Bilinmeyen Host -> 444 | PASS (statik): `default_server` + `server_name _` + `return 444` |
| 8 | Güvenlik başlıkları / CSP | PASS (statik): dört başlık `http` düzeyinde dahil ediliyor; sayfada inline stil/script ve dış kaynak yok. Gerçek yanıt başlıkları `NOT_RUN` |
| 9 | Healthcheck aracı imajla uyumlu mu? | `NOT_RUN`: `nginx:1.27.5-alpine` yerelde doğrulanamadı (daemon kapalı, imaj çekilmedi); BusyBox `wget --header` desteği beklenti |
| - | Sertleştirme | `read_only`, `cap_drop: ALL`, `no-new-privileges`, 0.25 CPU / 128 MiB sınırı çözülen yapılandırmada mevcut |
| - | `nginx -t`, konteyner başlatma, loglar, 405/444 davranışı | `NOT_RUN` |

Küçük notlar (değiştirilmedi): servis kaydında `health_check` alanı "GET /healthz" diyor, Host başlığı gereksinimini anmıyor; geri dönüş komutu yalnızca `stop`; portaldaki kayıtlı kaynak değeri (460 MiB) 2026-11-09 tarihli ve artık eski bir kayıt.

## 10. Deployment karar kapısı (SGAI-WEB01)

| Kriter | Beklenen | Kanıt | Durum |
|---|---|---|---|
| Git bütünlüğü | PASS | temiz ağaç, HEAD `49d422f`, 14 commit | PASS |
| Statik testler | PASS | 18 test dosyası PASS, 6 doğrulayıcı VALID | PASS |
| Compose yapılandırması | VALID | `config --quiet` çıkış 0 | PASS |
| Host portu | kullanılabilir | 8088'de dinleyen yok, dışlanan aralıkta değil | PASS (bağlama ile doğrulanmadı) |
| Docker Engine | mevcut ve erişilebilir | CLI var, **daemon erişilemiyor** | **FAIL** |
| RAM | WEB01 profiline uygun | 2,640 MiB kullanılabilir; konteyner sınırı 128 MiB (öneri 256 MiB). Docker Desktop/WSL VM'nin kendi tüketimi bu makinede **ölçülmedi** | **KANITLANAMADI** (tahmin yürütülmedi) |
| Disk | yeterli | 138,013 MiB boş; imaj boyutu ölçülmedi ama onlarca MB düzeyinde bir imaj için yer sorun değil | PASS |
| Nginx healthcheck | yapılandırma doğrulanmış | statik test PASS; çalıştırma `NOT_RUN` | PASS (statik) |
| Korunan servisler | etkilenmiyor | WEB01 dosyalarında Supabase/fitlog/5432x referansı yok; korunan portlar ayrı | PASS (statik) |
| Rollback planı | hazır | kayıtlı: `compose stop`; `down` (asla `-v` değil) ayrı onay | PASS (kısmi: yalnızca `stop` kayıtlı) |

**Karar: `BLOCKED_DEPENDENCY`.** Docker Engine çalışmadığı için servis deployment'a hazır sayılmadı; RAM yeterliliği de Docker'ın kendi yükü ölçülmeden kanıtlanamıyor. `READY_FOR_USER_APPROVAL` verilmedi.

Kapının yeniden değerlendirilmesi için gerekenler (hepsi kullanıcı eylemi/onayı): Docker Desktop'ın kullanıcı tarafından başlatılması; başladıktan sonra salt okunur envanter (çalışan konteynerler, bellek) ve RAM'in yeniden ölçümü; 8088 ve korunan portların tekrar kontrolü; ardından ayrı bir deployment fazı için açık onay.

## 11. Kaynak kısıtları ve öncelikler

Yapılandırılmış/planlanan değerler (ölçüm değil); aynı anda çalışma varsayılmaz.

| Servis | Kaynak profili | Değerlendirme (2,640 MiB kullanılabilir, Docker yükü bilinmiyor) | Aşama önerisi |
|---|---|---|---|
| SGAI-WEB01 | 0.25 CPU, 128 MiB (öneri 256) | en küçük ayak izi; engel Docker motoru | 1 |
| SGAI-AI01 (küçük sentetik demo) | ~256-512 MiB, Docker gerekmez, GPU kullanılmaz | bağımsız çalışabilir; port bağlama onay ister | 2 |
| SGAI-DB01 | 0.75 CPU, 1 GiB (öneri 1.5) | sayısal olarak sığabilir ama Docker yükü + yedek planı + istemci yolu eksik | 3 |
| SGAI-MON01 (hafif: Prometheus + Grafana) | 896 MiB sınır (+512 MiB Loki) | DB ile aynı anda değil; erişim yolu yok | 4 |
| SGAI-MLO01 | 0.5-1 GiB planı | yapılandırma yok (`NOT_READY`) | sonra |
| SGAI-BKP01 | Restic aday; depolama gerekir | araç/hedef/anahtar tanımsız (ADR-P21-010/011) | sonra |
| SGAI-DC01 | 2 vCPU, 3-4 GB VM | hipervizör seçilmedi; Home'da Hyper-V yok | sonra |
| SGAI-K8S01 | 2 vCPU / 2-4 GiB planlama profili | küme aracı yok; tek başına bile mevcut bütçeyi zorlar | sonra |

16 GB RAM ve 4 GB VRAM sınırı nedeniyle büyük model eğitimi veya birden çok ağır VM hedeflenmez. Bu sıralama bir deployment onayı değildir.

## 12. Açık ADR ve REL kararları

`ADR-P21-010` (FW-004 yönü) ve `ADR-P21-011` (Restic önkoşulları): `NEEDS_USER_APPROVAL`. `10.30.80.10` için gerçek ağ çakışma kontrolü yapılmadı; adresin boş olduğu varsayılmıyor. REL-01 ... REL-07: hepsi `NEEDS_USER_APPROVAL` (REL-03'e üç model adı bulgusu eklendi). Hiçbiri bu fazda karara bağlanmadı.

## 13. NOT_RUN / BLOCKED kontrolleri

`NOT_RUN`: `docker info`, `docker ps -a`, sunucu envanteri; imaj varlığı; konteyner başlatma; `nginx -t`; gerçek HTTP başlıkları ve CSP; healthcheck çalıştırma; 8088'e bağlama; PostgreSQL/Prometheus/Grafana/Loki; yedekleme/geri yükleme; CI (remote yok).
`BLOCKED`: Windows isteğe bağlı özellik sorgusu (yetki yükseltme gerekir; denenmedi).

## 14. Testler ve güvenlik kontrolleri

| Kontrol | Durum |
|---|---|
| 18 test dosyası | PASS |
| 6 doğrulayıcı | VALID |
| `git diff --check` | PASS |
| Markdown bağlantıları (359 dosya) | PASS (0 kırık) |
| Secret / mutlak yol taraması (497 takipli dosya) | PASS (0) |
| E-posta taraması | yalnızca `noreply@anthropic.com` (iki belgede, trailer anlatımı) |
| Değişen/yeni dosyalarda bilgisayar adı / kullanıcı adı | 0 (anlık görüntüde maskeli) |
| Supabase/fitlog sınırı | dokunulmadı; yeni dosyalarda referans yok |

## 15. Değişen dosyalar ve Git durumu

Değiştirilen (4): `docs/project/public-repository-readiness.md`, `docs/project/project-status.md`, `docs/project/deployment-readiness-matrix.md`, `docs/project/master-execution-tracker.md`. Oluşturulan (2): bu rapor ve `operations/phase-21/environment-inventory/phase-21.13-resource-snapshot.json`. Commit, stage, push, remote yok; HEAD `49d422f`.

## 16. Önerilen Faz 21.14 kapsamı

1. Bu fazın belge değişiklikleri için commit planı ve gerçek klon doğrulaması.
2. Kullanıcı Docker Desktop'ı kendisi başlatırsa: yalnızca salt okunur yeniden ölçüm (motor sürümü, çalışan konteynerler, Docker'ın bellek kullanımı, RAM, portlar) ve WEB01 kapısının yeniden değerlendirilmesi. Deployment ayrı ve açık onaylı bir faz olur.
3. Alternatif olarak önce açık kararlar: REL-01...07 ve ADR-P21-010/011.

Sonraki faza otomatik geçilmez.
