# Faz 21.28 - SGAI-DB01 felaket kurtarma tatbikatı (laboratuvar)

**Tarih:** 2026-11-18 (host saati +03:00, 09:54 - 09:55) · **Sonuç:** `DRILL_PASS`
Sentetik PostgreSQL verisi `pg_dump` ve Restic ile yedeklendi, yedekten sonra 100 satır yazıldı, veri volume'u silindi, son geçerli yedek geri yüklendi ve veri md5 ile doğrulandı. Bu bir laboratuvar tatbikatıdır.

> Bu bir laboratuvar tatbikatıdır. ADR-P21-010 ve ADR-P21-011 `NEEDS_USER_APPROVAL` durumundadır. RPO/RTO hedefleri `NOT_DEFINED`. Ölçülen değerler hedef değildir.
>
> Sınırlar: Docker Desktop'ı açılmış durumda bulundu; başlatılmadı veya kapatılmadı. WSL başlatılmadı. Yalnızca `docker run` ve `docker exec` kullanıldı; `docker compose` kullanılmadı. Oluşturulan kaynaklar yalnızca `sgai_dr_lab_*` adıyla adlandırıldı ve silindi. Proje kaynakları (`sgai_loki_data`, `sgai_alloy_data`, `sgai_grafana_data`) ve proje dışı konteynerler dokunulmadan kaldı. Parolalar yazdırılmadı, belgeye yazılmadı.

## 1. Ön kontroller

| Kontrol | Sonuç |
| --- | --- |
| Git | HEAD `270647b`, 26 commit, ağaç temiz |
| RAM (4 örnek, 5 sn aralıkla, MiB) | 2139 / 1568 / 1993 / 2157; en düşük 1568 (eşik 1536 üstünde) |
| Docker | sunucu sürümü 28.3.2 |
| Başlangıçta `sgai_dr_lab_*` kalıntısı | yok (konteyner, volume, ağ) |

Başlangıç konteyner listesi (proje dışı, değişmedi): 11 × `supabase_*_fitlog` (`Exited`) ve `focused_jones` (`Exited`).

## 2. İmajlar

| Bileşen | İmaj | Not |
| --- | --- | --- |
| PostgreSQL | `postgres:16.6-alpine` | `docker/compose/database/docker-compose.yml` satır 4'ten; ilk kullanımda çekildi |
| Yedekleme | `restic/restic:0.18.0` | sabit sürüm; ilk kullanımda çekildi |

## 3. Gizli değerler

İki rastgele değer, depo dışında `%TEMP%\sgai-dr-lab\` içinde `--env-file` dosyaları olarak üretildi. İçerikleri okunmadı ve yazdırılmadı. Tatbikat sonunda klasör silindi.

## 4. Adımlar (parolasız komutlar)

```powershell
docker network create --internal sgai_dr_lab_net
docker volume create sgai_dr_lab_pgdata
docker volume create sgai_dr_lab_dumps
docker volume create sgai_dr_lab_restic_repo
docker volume create sgai_dr_lab_restore
docker run -d --name sgai_dr_lab_pg --network sgai_dr_lab_net --memory 512m --env-file <pg.env> -e POSTGRES_DB=sgai_lab -v sgai_dr_lab_pgdata:/var/lib/postgresql/data -v sgai_dr_lab_dumps:/dumps postgres:16.6-alpine
docker exec sgai_dr_lab_pg pg_isready -U postgres -d sgai_lab
docker exec sgai_dr_lab_pg psql -U postgres -d sgai_lab -c "CREATE SCHEMA sgai_lab; CREATE TABLE sgai_lab.events (...); INSERT ... generate_series(1,10000) ..."
docker exec sgai_dr_lab_pg pg_dump -U postgres -d sgai_lab -Fc -f /dumps/sgai_lab.dump
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo restic/restic:0.18.0 -r /repo init
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo -v sgai_dr_lab_dumps:/data:ro restic/restic:0.18.0 -r /repo backup /data --tag sgai-dr-lab
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo restic/restic:0.18.0 -r /repo snapshots
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo restic/restic:0.18.0 -r /repo check
docker exec sgai_dr_lab_pg psql -U postgres -d sgai_lab -c "INSERT INTO sgai_lab.events(payload) SELECT 'post-backup-' || g FROM generate_series(1,100) g;"
docker stop sgai_dr_lab_pg ; docker rm sgai_dr_lab_pg ; docker volume rm sgai_dr_lab_pgdata
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo restic/restic:0.18.0 -r /repo snapshots --latest 1
docker run --rm --network none --env-file <restic.env> -v sgai_dr_lab_restic_repo:/repo -v sgai_dr_lab_restore:/restore restic/restic:0.18.0 -r /repo restore latest --target /restore
docker volume create sgai_dr_lab_pgdata2
docker run -d --name sgai_dr_lab_pg2 --network sgai_dr_lab_net --memory 512m --env-file <pg.env> -e POSTGRES_DB=sgai_lab -v sgai_dr_lab_pgdata2:/var/lib/postgresql/data -v sgai_dr_lab_restore:/restore:ro postgres:16.6-alpine
docker exec sgai_dr_lab_pg2 pg_restore -U postgres -d sgai_lab --no-owner --exit-on-error /restore/data/sgai_lab.dump
```

`<pg.env>` ve `<restic.env>` yer tutucudur; gerçek dosya yolları ve değerler belgede yazmaz.

## 5. Sonuçlar

| Değer | Sonuç |
| --- | --- |
| `N_BACKUP` (satır sayısı, yedek öncesi) | 10000 |
| `H_BACKUP` (md5) | `e7abbc8d1c8f7d0083cb48cb04fadb73` |
| Restic snapshot | `00b57950` (etiket `sgai-dr-lab`, yol `/data`, 50.288 KiB) |
| `restic check` | hatasız (`no errors were found`) |
| `restic restore latest` | `/restore/data/sgai_lab.dump`, 2 dosya/dizin, hatasız |
| `pg_restore` | çıkış kodu 0 |

## 6. Doğrulama

| Kontrol | Beklenen | Gözlenen | Sonuç |
| --- | --- | --- | --- |
| Satır sayısı | `N_BACKUP` (10000) | 10000 | PASS |
| md5 | `H_BACKUP` | `e7abbc8d1c8f7d0083cb48cb04fadb73` | PASS |
| `post-backup-` satırları | 0 (kayıp beklenir) | 0 | PASS |

Yedekten sonra yazılan 100 satır (toplam 10100) felaketle birlikte kayboldu; bu tasarım gereğidir.

## 7. Zaman çizelgesi ve ölçümler (+03:00)

| Olay | Zaman |
| --- | --- |
| Sentetik veri ve özet değeri (`T_SEED`) | 09:54:17 |
| Yedek tamamlandı (`T_BACKUP`) | 09:54:41 |
| Yedekten sonraki son yazma (`T_LAST_WRITE`) | 09:54:48 |
| Felaket: konteyner ve veri volume'u silindi (`T_DISASTER`) | 09:54:53 |
| Kurtarma tamamlandı, `pg_restore` sonrası (`T_RECOVERED`) | 09:55:14 |

- Gözlenen veri kaybı: **100 satır**.
- Gözlenen RPO (`T_LAST_WRITE − T_BACKUP`): **≈ 7,4 s**.
- Gözlenen RTO (`T_RECOVERED − T_DISASTER`): **≈ 21,3 s**.

Bu ölçümler yalnızca bu laboratuvar çalıştırmasına aittir; tekrarlanabilirlik ve üretim hedefi için bir kanıt değildir.

## 8. Temizlik

- `docker rm -f sgai_dr_lab_pg sgai_dr_lab_pg2`, ardından `sgai_dr_lab_pgdata2`, `sgai_dr_lab_dumps`, `sgai_dr_lab_restic_repo`, `sgai_dr_lab_restore` volume'ları ve `sgai_dr_lab_net` ağı kaldırıldı. `sgai_dr_lab_pgdata` daha önce felaket adımında silinmişti; tekrar silme denemesi "no such volume" döndürdü, bu beklenen bir durumdur.
- `%TEMP%\sgai-dr-lab\` klasörü silindi (`Test-Path` = `False`).
- Kontrol: `sgai_dr_lab_*` konteyneri, volume'u ve ağı kalmadı. `sgai_loki_data`, `sgai_alloy_data`, `sgai_grafana_data` duruyor. Proje dışı konteynerler başlangıçtaki listeyle aynı.
- İmajlar (`postgres:16.6-alpine`, `restic/restic:0.18.0`) bilinçli olarak silinmedi.

## 9. Sınırlar

- RPO ve RTO ölçümleri tek bir laboratuvar çalıştırmasından gelir.
- Yedek yalnızca bir `pg_dump` dosyasıdır; fiziksel yedek, WAL arşivleme veya uzak depo bu tatbikatın kapsamında değildir.
- Restic deposu aynı host üzerindeki bir Docker volume'udur; bağımsız bir yedek hedefi değildir.
- ADR-P21-010 ve ADR-P21-011 hâlâ onay bekliyor; bu tatbikat onları uygulamaz ve onay yerine geçmez.

## 10. Kayıt

Bu fazın tracker satırı, yalnızca bu belgeye ve bu fazın commit'ine atıfta bulunur. Önceki satırlar (21.13, 21.19, 21.23–21.27) değiştirilmedi.
