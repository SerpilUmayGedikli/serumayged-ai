# Phase 06 Validation — IAM

## Faz amacı, denetlenen dosyalar ve önceki inceleme

Bu faz merkezi identity mimarisini tasarlar; domain, DC, Samba, user/group veya GPO kurulumu yapmaz. Bu bütünlük denetiminde identity architecture, AD/domain topology, platform comparison, OU/group/GPO, Linux integration, service accounts, training, tests ve Faz 00–05 mimari/validation dosyaları incelendi. `docs/testing/phase-05-validation.md` artık mevcuttur; PostgreSQL rol/AD identity ayrımı korunmuştur.

## Başlangıç durumu, yapılan/değiştirilmeyen dosyalar

Başlangıçta domain, NetBIOS, DC/VLAN/IP, AGDLP ve temel offline test mevcut; OU alt bölümleri, GPO test/rollback ayrıntıları, LDAP/Kerberos güvenlik ayrıntıları ve servis bazlı lifecycle eksikti. Yalnız `identity/organizational-units.md`, `group-policy-design.md`, `service-account-design.md`, ilgili mimari dokümanlar, identity JSON/validator/test ve bu rapor güncellendi. Faz 00–05 dosyaları, gerçek sistem yapılandırmaları ve eğitim dosyaları değiştirilmedi.

## Mimari kararlar

Domain/forest `ad.serumayged.test`, NetBIOS `SERUMAYGED`; SGAI-DC01 planlanan Server VLAN 20 / `10.30.20.10` identity/DNS rolüdür. Zero-budget bir gelecek lab için Samba AD DC değerlendirilir; Windows Server AD, lisans mevcutsa tam Windows/GPO uyumluluğu referansıdır. Tüm bileşenler PLANNED; tek DC üretim yüksek erişilebilirliği iddia etmez.

## Tasarım kapsamı

OU/group/AGDLP, LDAP/LDAPS/Kerberos, GPO, Linux SSSD/realmd, DNS SRV, service-account, PAM/audit/lifecycle modelleri eklendi. PostgreSQL rollerinin AD kullanıcılarıyla aynı olmadığı, Nginx'in static/placeholder olduğu ve Domain Admins'in Linux root olmadığı açıkça belirtildi.

## Test sonuçları

| Kontrol | Sonuç |
|---|---|
| Offline identity-plan validator | Pass |
| Python tasarım/bütünlük testi ve syntax | Pass |
| Bash syntax ve offline Linux IAM aracı | Pass |
| PowerShell AST syntax | Pass |
| Gerekli belge/eğitim dosyası yapısı | Pass |
| Yasaklı mutasyon komutu taraması | Pass |
| Secret/credential taraması | Pass |
| Gerçek AD/LDAP/DNS/DC bağlantısı | **NOT_RUN** — servis yok ve bağlantı bu fazda yasak |
| Bütünlük denetimi sonrası WSL Bash yeniden çalıştırması | **NOT_RUN** — dış onay hizmeti kullanım limiti nedeniyle komut başlatılamadı; daha önceki Faz 06 offline Bash doğrulaması korunur |

## Mimari bağımlılık, sınırlama ve yapılmayan işlemler

Faz 03 DNS/VLAN planı SGAI-DC01 için `10.30.20.10`, Server VLAN 20 temelidir; Faz 01 Linux erişimi ayrı SSSD/sudo/SSH grup politikası gerektirir; Faz 05 PostgreSQL rol modeli AD account ile otomatik eşleşmez. Tek DC, second-DC/replication ve exact policy values içermez. Gerçek DC/Samba, LDAP/LDAPS/Kerberos bağlantısı, account/GPO/DNS/PAM/SSSD/SSH değişikliği, Docker ve ağ işlemi yapılmadı.

## Güvenlik / eksiklik / Faz 07

Gerçek account, password, key, certificate, GPO, PAM, SSH, DNS, firewall veya Docker değişikliği yapılmadı. MFA çözümü, second DC, exact password/lockout values, emergency-account custody ve service SPN'leri **NOT_DEFINED** ve implementation change control gerektirir. Faz 07 önerisi: yalnız onayla, offline backup/recovery veya monitoring tasarımı; gerçek identity deployment değildir.
