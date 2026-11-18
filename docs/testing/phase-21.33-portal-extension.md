# Faz 21.33 - Operasyon portalı genişletmesi (statik)

**Tarih:** 2026-11-18 · **Sonuç:** `STATICALLY_VALIDATED`
Portal statik kalır. Kurumsal kimlik bölümü, laboratuvar kanıt tablosu, etiket sözlüğü ve proje künyesi eklendi. Hiçbir servis çalıştırılmadı; Docker, WSL ve Nginx kullanılmadı.

> Sınırlar: `nginx -t` bu fazda `NOT_RUN`. Laboratuvar durumları yalnızca kanıt belgesi olan kayıtlara dayanır; 21.30–21.32 için kanıt belgesi yok, Bölüm B `NOT_RUN` (RAM kapısı). Kurgusal kişi ve kurum bilgileri dışında gerçek IP, gizli değer veya kullanıcı adı yok.

## 1. Değişen dosyalar

| Dosya | Değişiklik |
| --- | --- |
| `web/nginx/html/index.html` | Navigasyona iki bağlantı (`#identity`, `#lab-evidence`); üst kimlik bölümü; laboratuvar kanıt tablosu; etiket sözlüğü (`#glossary`); alt proje künyesi (`#identity-footer`). |
| `web/nginx/html/data/phase-21-status.json` | `labs` alanı eklendi; `services` alanı aynen korundu. |
| `tests/phase_21/test_frontend_portal_extension.py` | Yeni statik test (standart kütüphane, `html.parser`). |
| `docs/testing/phase-21.33-portal-extension.md` | Bu belge. |

Mevcut `test_frontend.py` ve `test_frontend_a11y.py` değiştirilmedi.

## 2. Kurumsal kimlik

- Üst bölüm: SERUMAYGED AI Technologies; "Sınırların Ötesinde Zekâ" (Intelligence Beyond Boundaries); "Kurgusal eğitim laboratuvarı" uyarısı.
- Alt bölüm: proje sahibi (Serpil Umay Gedikli), kurgusal merkez (Ankara, Türkiye), kurgusal çalışan modeli (30 çalışan), beş departman.

## 3. Laboratuvar kanıt tablosu

| Faz | Laboratuvar | Durum | Not | Kanıt belgesi |
| --- | --- | --- | --- | --- |
| 21.28 | SGAI-DB01 felaket kurtarma tatbikatı | `LAB_VERIFIED` | Tatbikat geçti; tek lab çalıştırmasında RPO ≈ 7,4 s, RTO ≈ 21,3 s (hedef değil) | `docs/testing/phase-21.28-dr-drill-db01.md` |
| 21.30 | dc01-identity | Bölüm A `STATICALLY_VALIDATED`; Bölüm B `NOT_RUN` | RAM kapısı bekliyor | kanıt belgesi yok |
| 21.31 | mon01-alerting | Bölüm A `STATICALLY_VALIDATED`; Bölüm B `NOT_RUN` | RAM kapısı bekliyor | kanıt belgesi yok |
| 21.32 | net01-vpn | Bölüm A `STATICALLY_VALIDATED`; Bölüm B `NOT_RUN` | RAM kapısı bekliyor; WireGuard çekirdek kontrolü de Bölüm B'de | kanıt belgesi yok |

Her satırın notunda "Laboratuvar kanıtıdır; üretim doğrulaması değildir." yazar. Active Directory ve OPNsense/pfSense tasarımları `DESIGNED` olarak kalır; laboratuvarlar bunların yerine geçmez.

## 4. Etiket sözlüğü ve bilinçli sınır

Sözlükteki etiketler `CLAUDE.md` bölüm 7 listesinden alınır: `DESIGNED`, `PLANNED`, `IMPLEMENTED`, `STATICALLY_VALIDATED`, `TESTED_WITH_FIXTURES`, `LAB_VERIFIED`, `RUNTIME_PARTIAL`, `PIPELINE_PARTIAL`, `LAB_PARTIAL`, `NOT_RUN`, `NOT_VERIFIED`, `BLOCKED`, `BLOCKED_RESOURCE_LIMIT`, `BLOCKED_DEPENDENCY`.

Sözlük, portalda kullanılan etiketleri listeler; sayfanın altındaki not, kullanılmayan etiketlerin listelenmediğini ve tam listenin `CLAUDE.md` bölüm 7'de olduğunu söyler. Not, yasaklı iki kelimeyi içermez.

**Sapma kaydı:** 21.33 etiket sözlüğü tam liste değil; iki etiket çıkarıldı (gerekçe: mevcut `test_frontend.py` kuralı; bu etiketler hiçbir servise uygulanmıyor). Sahip onayı: 12:49.

Testler: sözlükteki her etiketin `CLAUDE.md` bölüm 7'de olduğu kontrol edilir; çıkarılan iki etiketin sözlük bölümünde bulunmadığı ayrıca doğrulanır. Mevcut `test_frontend.py` içindeki "No phase is DEPLOYED" cümlesi değiştirilmedi.

## 5. Harici kaynak ve kısıtlar

- Harici `http(s)://` kaynağı, harici betik, stil veya yazı tipi yok. Tek betik yerel `/assets/site.js`.
- JSON, sayfa tarafından JavaScript ile okunmaz (mevcut test `fetch(` kullanımını yasaklıyor); tablo değerleri JSON ile elle eşleştirilir ve test bu eşleşmeyi doğrular.
- Yeni tablo için ayrı CSS eklenmedi; mevcut stiller ve varsayılan tablo görünümü kullanıldı.

## 6. Testler (sistem Python)

| Test | Sonuç |
| --- | --- |
| `test_frontend.py` (mevcut) | PASS |
| `test_frontend_a11y.py` (mevcut) | PASS |
| `test_operational.py` (portal kanıt JSON'unu okur) | PASS |
| `test_repo_integrity.py` | PASS |
| `test_frontend_portal_extension.py` (yeni) | PASS: kimlik metni, 4 satırlık tablo, JSON–tablo eşleşmesi, harici kaynak yok, sözlük ⊆ bölüm 7 (14 etiket), `RUNTIME_VERIFIED`/`DEPLOYED` yok |
| `git diff --check` | temiz |

## 7. Açık notlar

- Mevcut sayfada (Faz 21.2–21.3'ten kalan) `AWAITING_APPROVAL` ve `LAB_VALIDATED` etiketleri görünüyor. `AWAITING_APPROVAL` ve `READY_FOR_REVIEW` `CLAUDE.md` bölüm 7 listesinde yok; `LAB_VALIDATED` yerine `LAB_VERIFIED` tanımlı. Bu eski içerik bu fazda değiştirilmedi; ayrı bir düzeltme fazı gerekir.
- SGAI-WEB01 kartı mevcut haliyle `AWAITING_APPROVAL` gösteriyor (bu fazda değişmedi).
