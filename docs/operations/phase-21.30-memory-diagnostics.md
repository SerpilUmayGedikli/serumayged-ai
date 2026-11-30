# Faz 21.30 Bölüm B.1 - Bellek baskısı teşhisi

**Tarih:** 2026-11-30, 21:51:03 - 21:52:28 (+03:00) · **Tür:** salt okunur teşhis · **Karar:** `MEMORY_PRESSURE_CONFIRMED`

Bu belge, SGAI-DC01 kimlik laboratuvarının (Faz 21.30 Bölüm B) çalıştırılamamasının nedenini inceler. Laboratuvar çalıştırılmadı; FreeRADIUS doğrulaması yapılmadı. Bu teşhis, laboratuvar için çalıştırma onayı yerine geçmez.

> Sınırlar: Docker Desktop, Docker Engine ve WSL başlatılmadı, durdurulmadı veya yeniden başlatılmadı. Hiçbir işlem sonlandırılmadı, ayar değiştirilmedi (`.wslconfig`, Docker Desktop kaynakları), container/image/volume/network oluşturulmadı veya silinmedi. Supabase/fitlog kaynaklarına dokunulmadı. Kullanıcı adı, host adı ve kişisel yollar bu belgeye yazılmadı.

## 1. Kullanılan komutlar (yalnızca okuma)

| Amaç | Komut |
|---|---|
| Bellek ve sayfa dosyası | `Get-CimInstance Win32_OperatingSystem`, `Win32_PerfFormattedData_PerfOS_Memory`, `Win32_PageFileUsage` (6 ölçüm, 10 sn arayla) |
| İşlemler | `Get-Process` (işlem adına göre gruplanmış çalışma kümesi ve özel bellek) |
| Docker | `docker context show`, `docker info`, `docker ps -a --format '{{.State}}'` |
| Docker Desktop ayarları | Docker Desktop ayar dosyasından yalnızca kaynak ve WSL anahtarları okundu |
| WSL | `wsl --list --verbose`, kullanıcı profilindeki `.wslconfig` (yalnızca `[wsl2]`, `memory`, `swap` satırları), `Win32_Process` ile `wsl.exe`/`wslhost.exe` üst süreçleri |

## 2. Windows bellek ölçümleri

Toplam fiziksel RAM: **16.074 MiB**.

| Saat | Kullanılabilir | Boş | Kullanılan | Bekleme (standby) | Commit | Commit sınırı | Sayfa dosyası kullanımı | Sayfa girişi/sn |
|---|---|---|---|---|---|---|---|---|
| 21:51:04 | 1.697 | 491 | 15.583 | 769 | 29.944 | 36.347 | 3.511 | 3 |
| 21:51:30 | 1.437 | 1.397 | 14.678 | 795 | 30.116 | 36.347 | 3.510 | 773 |
| 21:51:41 | 1.353 | 1.359 | 14.715 | 803 | 30.012 | 36.347 | 3.472 | 127 |
| 21:51:52 | 1.184 | 1.234 | 14.841 | 772 | 30.108 | 36.347 | 3.375 | 0 |
| 21:52:03 | 1.453 | 1.461 | 14.613 | 794 | 29.827 | 36.347 | 3.374 | 0 |
| 21:52:14 | 1.358 | 1.366 | 14.708 | 891 | 29.839 | 36.347 | 3.355 | 31 |

Değerler MiB'dır. Sayfa dosyası: ayrılan 20.272 MiB, bu oturumdaki tepe kullanım 4.710 MiB. İlk ölçümde "boş" değerin düşük, "kullanılabilir" değerin yüksek olması ölçüm anındaki anlık bir dalgalanmadır; sonraki beş ölçümde iki değer birbirine yakındır.

### Uygulama grupları (çalışma kümesi, MiB)

| Saat | Tarayıcılar | IDE/AI/node | WSL sanal makinesi (vmmemWSL + wsl süreçleri) | Docker Desktop süreçleri | Defender |
|---|---|---|---|---|---|
| 21:51:04 | 4.695 (56 süreç) | 2.370 (27) | 1.494 | 294 (7) | 285 |
| 21:51:30 | 4.852 | 2.382 | 1.499 | 295 | 277 |
| 21:51:41 | 4.856 | 2.394 | 1.499 | 295 | 281 |
| 21:51:52 | 4.988 | 2.409 | 1.496 | 295 | 278 |
| 21:52:03 | 4.738 | 2.384 | 1.497 | 294 | 284 |
| 21:52:14 | 4.673 | 2.442 | 1.495 | 295 | 291 |

### En çok bellek kullanan 15 işlem (21:52:14)

| İşlem | Adet | Çalışma kümesi (MiB) | Özel bellek (MiB) |
|---|---|---|---|
| chrome | 28 | 4.052 | 4.370 |
| claude (asistan uygulaması) | 16 | 1.870 | 3.343 |
| vmmemWSL (WSL2 sanal makinesi) | 1 | 1.255 | 2.480 |
| svchost | 97 | 1.019 | 576 |
| msedgewebview2 | 21 | 553 | 1.595 |
| Notion | 5 | 520 | 1.077 |
| ChatGPT | 10 | 413 | 972 |
| node | 9 | 399 | 821 |
| MsMpEng (Defender) | 1 | 265 | 485 |
| Memory Compression | 1 | 224 | 8 |
| powershell | 2 | 173 | 140 |
| conhost | 30 | 169 | 44 |
| steamwebhelper | 7 | 151 | 761 |
| com.docker.backend | 2 | 136 | 180 |
| explorer | 1 | 135 | 285 |

Docker Desktop süreçleri tek tek: `com.docker.backend` 113 + 23 MiB, dört `Docker Desktop` süreci 63 + 46 + 16 + 9 MiB, `com.docker.build` 25 MiB.

## 3. Docker Desktop

| Kontrol | Sonuç |
|---|---|
| Engine | erişilebilir; sürüm 28.3.2; context `desktop-linux` |
| Backend | WSL2 (çekirdek `5.15.167.4-microsoft-standard-WSL2`; `docker-desktop` dağıtımı çalışıyor) |
| Konteynerler | 14, hepsi `exited`; çalışan 0 (fitlog/Supabase konteynerleri dahil) |
| İmajlar | 27 |
| Engine'in gördüğü bellek | 12.543.434.752 bayt (yaklaşık 11,7 GiB); 20 CPU |
| Kaynak sınırı | Docker Desktop ayarında ayrı bir bellek değeri yok; WSL2 backend'de sınırı `.wslconfig` belirler |
| WSL entegrasyonu | `Ubuntu` ve `Ubuntu-24.04` dağıtımları için açık; otomatik başlatma kapalı |

## 4. WSL2

| Kontrol | Sonuç |
|---|---|
| Dağıtımlar | `Ubuntu` Running, `Ubuntu-24.04` Running, `docker-desktop` Running |
| Neden çalışıyorlar | `wsl.exe` süreçlerinin komut satırlarına göre iki kullanıcı dağıtımını Docker Desktop'ın WSL entegrasyonu başlatmış (`-d Ubuntu ... docker-desktop-user-distro proxy`, `-d Ubuntu-24.04 ... proxy`) |
| `.wslconfig` | var: `[wsl2]`, `memory=12GB`, `swap=4GB`. 25 Kasım'daki ölçümde bu dosya yoktu |
| WSL sanal makinesi | `vmmemWSL`: çalışma kümesi 1.255 MiB, özel bellek 2.480 MiB |
| `wsl.exe` + `wslhost.exe` | 24 süreç (6'sı Docker backend, 6'sı WSL servisi, 12'si başka `wsl.exe` altında); her biri 5-12 MiB |

## 5. Darboğaz değerlendirmesi

1. **Boş RAM'in düşük olmasının başlıca nedeni:** tek bir neden yok. Belleğin büyük kısmını açık uygulamalar tutuyor: tarayıcılar yaklaşık 4,7 GiB (Chrome 4,0-4,1 GiB), asistan uygulaması ve node yaklaşık 2,4 GiB, Notion/ChatGPT/WebView2/Steam yaklaşık 1,7 GiB. Bunlara WSL sanal makinesi (yaklaşık 1,25 GiB çalışma kümesi) ve sistem servisleri (svchost yaklaşık 1 GiB) ekleniyor.
2. **Çalışan konteyner olmaması bellek kullanımını açıklıyor mu?** Kısmen. Durmuş konteynerler bellek tutmaz, ama Docker Desktop açık olduğu sürece WSL2 sanal makinesi çalışır ve konteyner olmadan da yaklaşık 1,25 GiB çalışma kümesi, 2,5 GiB özel bellek tutuyor. Docker Desktop'ın Windows süreçleri yalnızca yaklaşık 0,3 GiB.
3. **WSL2/Vmmem önemli miktarda RAM tüketiyor mu?** Evet, orta düzeyde: tarayıcılardan ve asistan uygulamasından sonra üçüncü büyük kullanıcı. `.wslconfig` sanal makinenin 12 GiB'a kadar büyümesine izin veriyor; şu an bunun çok altında.
4. **Sayfa dosyası bellek baskısına işaret ediyor mu?** Evet, orta düzeyde. Commit, sınırın yaklaşık %82'si (yaklaşık 30,0 / 36,3 GiB) ve sayfa dosyasında 3,4 GiB kullanımda (tepe 4,7 GiB). Ölçüm penceresinde sayfa girişi çoğunlukla düşük (0-127/sn, bir kez 773/sn); sürekli takas (thrashing) gözlenmedi.
5. **Bellek tüketimi sabit mi?** 70 saniyelik pencerede kullanılabilir bellek 1.184-1.697 MiB arasında dalgalandı; belirgin bir artış veya azalış eğilimi yok. Daha uzun süreli bir eğilim bu teşhiste ölçülmedi.
6. **1.800 MiB hedefi gerçekçi mi?** Mevcut uygulamalar açıkken hayır. Hedef için en az yaklaşık 0,5 GiB'ın, güvenli bir pay için 1 GiB'ın kalıcı olarak boşalması gerekiyor.

## 6. Güvenli seçenekler (hiçbiri uygulanmadı)

Faydaya ve riske göre sıralı; hepsi kullanıcının kendi işlemidir.

| # | Seçenek | Beklenen fayda | Risk | Geri alma | Diğer projelere etkisi |
|---|---|---|---|---|---|
| 1 | Chrome sekmelerini/pencerelerini kapatmak | en yüksek: 4 GiB'a kadar | kaydedilmemiş iş kaybı | sekmeleri yeniden açmak | yok |
| 2 | Notion, ChatGPT masaüstü, Steam gibi şu an gerekmeyen uygulamaları kapatmak | yaklaşık 1-1,5 GiB | düşük | yeniden açmak | yok |
| 3 | Laboratuvar sırasında başka ağır iş (derleme, ikinci bir asistan oturumu) çalıştırmamak | dalgalanmayı azaltır | yok | - | yok |
| 4 | `.wslconfig` içinde `memory` değerini düşürmek veya `autoMemoryReclaim` eklemek | sanal makinenin büyümesini sınırlar; şu anki tüketimi hemen düşürmez | WSL yeniden başlatılmalı; fitlog/Supabase için ayrılan bellek de azalır | dosyayı eski haline getirmek | Supabase/fitlog performansını etkileyebilir |
| 5 | Docker Desktop'ın `Ubuntu`/`Ubuntu-24.04` entegrasyonunu kapatmak | küçük ve belirsiz; iki dağıtım aynı sanal makinede çalışıyor | WSL içinden `docker` kullanan iş akışları (fitlog dahil) bozulabilir | ayarı geri açmak | **önerilmez**: fitlog etkilenebilir |
| 6 | `wsl --shutdown` | sanal makinenin yaklaşık 2,5 GiB'ını boşaltır | Docker Engine de durur; laboratuvar Docker'a ihtiyaç duyduğu için amaca ters | Docker Desktop'ı yeniden açmak | **önerilmez** |
| 7 | Laboratuvarın RAM eşiğini düşürmek | - | laboratuvar standardı ve `CLAUDE.md` kuralı değişir; host kararlılığı riski | - | **önerilmez**; ancak ADR ile değerlendirilebilir |

## 7. Karar

**`MEMORY_PRESSURE_CONFIRMED`**: mevcut durumda boş bellek 1.536 MiB eşiğinin altında dalgalanıyor ve 1.800 MiB hedefi sağlanamıyor. Laboratuvar çalıştırılmamalı.

Seçenek 1 ve 2 uygulandıktan sonra ayrı bir salt okunur ölçüm yapılabilir. Faz 21.30 Bölüm B'nin çalıştırılması için açık onay (`OWNER_EXECUTION_APPROVAL=GRANTED`) ayrıca gerekir; bu teşhis o onayı içermez.

## 8. Sınırlamalar

- Ölçüm penceresi yaklaşık 70 saniyedir; gün içindeki değişim ölçülmedi.
- Çalışma kümesi ve özel bellek, paylaşılan sayfalar nedeniyle toplanınca fiziksel RAM'i aşabilir; gruplar arası karşılaştırma için kullanıldı.
- WSL sanal makinesinin içindeki dağıtım bazında bellek dağılımı ölçülmedi (bunun için dağıtıma girmek gerekir; yapılmadı).
- Docker Desktop'ın kaynak ayarları yalnızca ayar dosyasından okunabildiği kadarıyla raporlandı.
