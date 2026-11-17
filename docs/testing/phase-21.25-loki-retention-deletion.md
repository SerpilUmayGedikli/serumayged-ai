# Faz 21.25 - Loki 24 saatlik retention silme kontrolü (Bölüm 2)

**Tarih:** 2026-11-18 (host saati +03:00, kontrol 01:02) · **Sonuç:** `BLOCKED`
Loki bu oturumda çalışmadığı için silme kontrolü yapılamadı. Adım 2-4 `NOT_RUN`, Alloy fmt `NOT_RUN`. Hiçbir silme sonucu iddia edilmiyor.

> Sınırlar: Loki yeniden başlatılmadı (kurala göre). `loki` dışında hiçbir servis başlatılmadı. Docker Desktop açılmadı/kapatılmadı, WSL başlatılmadı. `-v`, volume silme ve prune kullanılmadı. Proje dışı konteynerlere dokunulmadı. `loki.yml`, Compose dosyası ve test dosyaları değiştirilmedi.

## 1. Bölüm 1 değerleri

Bu oturumda Bölüm 1 çıktıları (T_start, T_mark, önceki smoke satır sayısı, önceki dosya sayısı, Alloy fmt sonucu) **mevcut değil**; bu değerler yazılmadı. Faz 21.23'te bilinen tek gözlem: smoke satırları 17.11.2026 yaklaşık 19:40 (+03:00) zaman damgalı, üç satır; bu değer bu faz için yeniden kanıtlanmadı.

## 2. Ön kontrol (Adım 1)

| Kontrol | Sonuç |
|---|---|
| HEAD | `32932e5` (beklenen `32932e5`) |
| Commit sayısı | 23 (beklenen 23) |
| `git status --short` | boş |
| Loki konteyneri | yok; `loki` servisi çalışmıyor (son çalıştırma Faz 21.24 temizliğinde kaldırıldı) |
| Saat | 01:02 (+03:00), 18.11.2026 |

Loki çalışmadığı için Adım 2-4 `NOT_RUN` olarak işaretlendi. Kural gereği Loki yeniden başlatılmadı.

## 3. Adım 2-4 sonuçları

| Adım | Sonuç |
|---|---|
| 2 - smoke satırları (`query_range`) | `NOT_RUN` (Loki çalışmıyor) |
| 3 - dosya sayısı (`find /loki -type f`) | `NOT_RUN` |
| 4 - silme logları (`docker logs --since 3h`) | `NOT_RUN` |

## 4. Adım 5 sınıflandırma

Tablodaki karşılık: Adım 2 çalıştırılmadı → `NOT_RUN`. Silme sonucu `VERIFIED`, `INDIRECT`, `NOT_OBSERVED` veya `FAIL` olarak sınıflandırılmadı.

## 5. Alloy fmt (Bölüm 1)

`NOT_RUN`. Alloy kontrolü için bir Alloy konteyneri gerekiyor; bu oturumun kuralı yalnızca `loki` servisine izin veriyor. Yapılandırma `monitoring/config/alloy/config.alloy` için statik testler Faz 21.24'te geçti, ancak `alloy fmt` doğrulaması yapılmadı.

## 6. Loki durumu (Adım 6)

- `stop loki` ve `rm -f loki`: Loki konteyneri zaten yoktu; komutlar yeni bir konteyner oluşturmadı.
- `docker ps -a`: proje dışı 12 konteyner listelendi; proje monitoring konteyneri yok.
- `sgai_loki_data`, `sgai_alloy_data`, `sgai_grafana_data`: üçü de listede duruyor.

## 7. Proje dosyaları (Adım 7)

- Bu belge: yeni (`docs/testing/phase-21.25-loki-retention-deletion.md`).
- Tracker: son tablo satırının altına 21.25 satırı eklendi; diğer satırlar değişmedi.
- `docs/project/project-status.md`: 24 saatlik silme durumunu gösteren ayrı bir satır **yok**. MON01 satırı genel Loki çalıştırmasını anıyor ama silme durumu içermiyor; dosya değiştirilmedi.

## 8. Testler (Adım 8)

- 22 test dosyası: **22/22 PASS**.
- 6 doğrulayıcı: **6/6 VALID**.
- `git diff --check`: boş (rc 0).

## 9. Sonuç

**`BLOCKED`**: silme kontrolü için gerekli Loki çalışması yok; Bölüm 1 değerleri bu oturumda bulunmuyor. Silme için bir sonraki denemede Loki'nin, Adım 1'deki saat eşiği geçildikten sonra ve Bölüm 1 değerleri kaydedilerek yeniden başlatılması gerekir.
