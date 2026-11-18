# dc01-identity: SGAI-DC01 kimlik laboratuvarı (OpenLDAP + FreeRADIUS)

Bu laboratuvar, ilk mimarinin Modül 4 (Active Directory, OpenLDAP, FreeRADIUS) hedefini açık kaynak araçlarla küçük ölçekte kanıtlar: merkezi dizin, grup tabanlı VPN yetkisi ve "işten ayrılma" süreci.

Bu laboratuvar Active Directory'nin yerine geçmez. AD tasarımı (`identity/`, `architecture/active-directory-design.md`) `DESIGNED` olarak kalır.

## 1. Amaç ve mimari yer

- Sunucu: **SGAI-DC01** (planlanan kimlik servisi; mantıksal kimlik).
- Modül: **M4** (Active Directory, OpenLDAP, FreeRADIUS).
- Kapsam: 5 laboratuvar kullanıcısı, 6 grup, bir servis hesabı, LDAP ve RADIUS entegrasyonu, bir işten ayrılma süreci.
- Kullanıcı sayısı (30 çalışan) ölçeğinde değildir; yalnızca kavram kanıtıdır.

## 2. AD ile kavram eşlemesi

| AD kavramı | Bu laboratuvardaki karşılığı | Not |
| --- | --- | --- |
| Domain `ad.serumayged.test` | LDAP base DN `dc=ad,dc=serumayged,dc=test` | Yalnızca laboratuvar; gerçek DNS yok. |
| Organizational Unit | `ou=Users`, `ou=Groups`, `ou=ServiceAccounts`, `ou=DisabledAccounts` | Adlar `identity/organizational-units.md` belgesinden alındı. |
| Security Group | `groupOfNames` (`cn=sgai-*`) | Grup adları prompttaki sabit listeye göre; `identity/group-design.md` standardı (`GG_<Departman>_<Rol>`) bu laboratuvarda uygulanmadı (bkz. §9). |
| Kullanıcı hesabı | `inetOrgPerson` (`uid=...`) | Parolalar yalnızca çalışma anında atanır. |
| Servis hesabı | `uid=svc-radius,ou=ServiceAccounts` | Bağlama hesabı; salt okunur olması beklenir. |
| NPS / RADIUS | FreeRADIUS 3.2.10 | Ağ erişim kararı; `sgai-vpn-users` grubu denetlenir. |
| Hesabı devre dışı bırakma | `leaver.ps1` (grup çıkarma, parola değiştirme, `ou=DisabledAccounts` taşıma) | Basit bir süreçtir; AD'nin hesap kilitleme ve Kerberos iptalini kapsamaz. |

## 3. Topoloji

```mermaid
flowchart LR
    C[Laboratuvar istemcisi<br/>radtest, konteyner içinden] -->|UDP 1812| R[freeradius<br/>SGAI-DC01]
    R -->|LDAP + StartTLS 389| L[openldap<br/>SGAI-DC01]
    subgraph net [sgai_lab_dc01_identity_net - internal]
        R
        L
    end
```

Host'a port yayını yok. Tüm trafik laboratuvar ağı içinde kalır.

## 4. Dosyalar

| Dosya | Görev |
| --- | --- |
| `docker-compose.yml` | Servisler, ağ, volume'lar, `env_file` ile gizli değerler |
| `ldap/seed.ldif` | OU'lar, kullanıcılar, gruplar, servis hesabı (parola yok) |
| `ldap/disabled-ou.ldif` | `ou=DisabledAccounts` |
| `freeradius/clients.conf` | Yalnızca `127.0.0.1` istemcisi; sır ortam değişkeninden |
| `freeradius/mods-available/ldap` | LDAP bağlantısı, kullanıcı ve grup araması |
| `freeradius/sites-available/default` | Politika: yalnızca `sgai-vpn-users` kabul |
| `run.ps1` | `up`, `test`, `down`, `all` modları ve 13 senaryo |
| `leaver.ps1` | İşten ayrılma süreci ve AUDIT satırları |

## 5. Çalıştırma

```powershell
powershell -ExecutionPolicy Bypass -File labs/dc01-identity/run.ps1 -Mode all
```

Ayrı modlar: `-Mode up`, `-Mode test`, `-Mode down`. `all` kurulum, test ve temizliği art arda çalıştırır; test hata verse bile temizlik çalışır.

Ön koşul: Docker engine çalışıyor olmalı ve boş RAM (4 ölçümün en düşüğü) en az 1536 MiB olmalı. Bu kontrol `up` modunda yapılır.

Gizli değerler `$env:TEMP\sgai-lab\dc01-identity\` altında üretilir; `down` ile silinir. Hiçbir parola çıktıya veya depoya yazılmaz.

Temizlik yalnızca şu komutla yapılır (`run.ps1 -Mode down` bunu çalıştırır):

```powershell
docker compose -p sgai-lab-dc01-identity -f labs/dc01-identity/docker-compose.yml down -v --remove-orphans
```

## 6. Senaryolar

| Senaryo | Beklenen |
| --- | --- |
| S1-ldap-inventory | `ou=Users` altında 5 kullanıcı, `ou=Groups` altında 6 grup |
| S2-ldap-bind-ok | `ai.engineer` doğru parolayla bağlanır |
| S3-ldap-bind-wrong | Yanlış parola: hata kodu 49 |
| S4-ldap-starttls | StartTLS ile arama başarılı |
| S5-svc-readonly | `svc-radius` başka bir kullanıcıyı değiştiremez (reddedilir) |
| S6-radius-accept | `ai.engineer` → `Access-Accept` |
| S7-radius-reject-group | `intern` (VPN grubunda değil) → `Access-Reject` |
| S8-radius-reject-password | `devops` yanlış parola → `Access-Reject` |
| S9-leaver | `leaver.ps1 -User ai.engineer` çıkış kodu 0 |
| S10-leaver-ldap | Bind başarısız; `ou=Users` altında yok; `ou=DisabledAccounts` altında var; hiçbir grupta üye değil |
| S11-leaver-radius | Eski parola ile `Access-Reject` |
| S12-others-unaffected | `devops` → `Access-Accept` |
| S13-auth-log | FreeRADIUS logunda `Login OK` ve en az 3 `Login incorrect` satırı |

## 7. İşten ayrılma süreci (`leaver.ps1`)

1. Kullanıcının bulunduğu tüm gruplardan çıkarır.
2. Parolayı rastgele, kaydedilmeyen bir değere çevirir.
3. Girdiyi `ou=DisabledAccounts` altına taşır.

Her adım tek satırlık bir denetim kaydı yazar: `AUDIT <zaman> leaver <uid> <adım> OK|FAIL`. Bir adım başarısızsa sonrakine geçilmez ve çıkış kodu 1 olur.

## 8. Sınırlar

- Laboratuvar sertifikası kullanılır; LDAP tarafında sertifika doğrulaması kapalıdır (`require_cert = allow`). Bu üretim için kabul edilemez bir ayardır.
- Tek dizin sunucusu; yüksek erişilebilirlik yok.
- Kalıcı veri yok; gerçek kullanıcı, gerçek parola veya gerçek ağ yok.
- MFA yok.
- FreeRADIUS grup denetimi sözdizimi ve kimlik doğrulama loglarının açık olması (S13) Bölüm B'de çalıştırılarak doğrulanacaktır; statik olarak doğrulanmadı.
- `labs` dizini yalnızca yerel laboratuvar içindir; `LAB_VERIFIED` durumu `RUNTIME_VERIFIED` veya `DEPLOYED` değildir.

## 9. Sapmalar ve açıklamalar

- OU adları: prompttaki `People`/`Disabled` yerine `identity/organizational-units.md` belgesindeki `Users`/`DisabledAccounts` kullanıldı.
- Grup adları: prompttaki `sgai-*` adları kullanıldı; `identity/group-design.md` standardı (`GG_<Departman>_<Rol>`) bu laboratuvara uygulanmadı.
- FreeRADIUS imajı: `freeradius/freeradius-server:3.2.10`; Docker Hub etiket sayfasında varlığı ve RC/beta olmadığı doğrulandı (yalnızca ilk sayfa kontrol edildi).
