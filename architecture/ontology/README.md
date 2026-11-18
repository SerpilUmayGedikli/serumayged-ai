# SGAI altyapı ontolojisi (Faz 21.27)

Bu klasör, depodaki gerçek dosyalardan üretilen bir bilgi grafiğini, bu grafiği kurallarla doğrulamayı ve yeterlilik sorularıyla sorgulamayı içerir. Durum: **statik**; hiçbir servis başlatılmadı, hiçbir konteyner veya ağ oluşturulmadı.

## 1. Amaç

- **Modellenen:** mantıksal sunucular (`SGAI-*`), Compose servisleri, imajlar ve etiketleri, Docker ağları (internal bayrağı dahil), adlandırılmış volume'lar, host port yayınları, ADR kayıtları ve durumları, ve 12 modül adı.
- **Modellenmeyen:** çalışma zamanı durumu, sağlık kontrolü sonuçları, `VERIFIED` / `INDIRECT` / `NOT_RUN` gibi doğrulama etiketleri, dağıtım onayı, gerçek ağ durumu. Bunlar bir statik grafikten çıkarılamaz.

## 2. Ajan destekli ontoloji yöntemi

| Rol | Dosya | Ne yapar |
| --- | --- | --- |
| Çıkarıcı ajan | `agents/extract.py` | Dört kaynağı okur, sıralı N-Triples üretir. Deterministik; LLM ve ağ çağrısı yok; yalnızca standart kütüphane. |
| Doğrulayıcı ajan | `agents/validate.py` | `shapes/sgai-shapes.ttl` kurallarını pySHACL ile uygular; ihlalleri `known-findings.json` ile karşılaştırır. |
| Sorgu ajanı | `agents/query.py` | `queries/` altındaki yeterlilik sorularını SPARQL olarak çalıştırır. |
| Owner (insan) | `architecture/architecture-decisions/architecture-decision-register.md` (bölüm 16) | Ontoloji tasarımını ADR ile onaylar. |

İlke: **ajan önerir, deterministik araç üretir ve doğrular, owner onaylar.** Şema değişikliği yalnızca ADR ile yapılır. Veri veya kural, testin geçmesi için değiştirilmez; bulgu, `known-findings.json` içinde kayıt olarak kalır.

Kaynaklar:
- `docker/compose/**/docker-compose.yml` (izlenen dosyalar)
- `labs/*/docker-compose.yml` (izlenen dosyalar; laboratuvar servisleri IRI `sgai:service/labs/<lab-id>/<servis>` ile eklenir; `hostedOn` değeri servisteki `x-sgai-server` alanından alınır; `x-sgai-role: external-client` servisleri ontolojiye eklenmez)
- `operations/phase-21/service-registry.json`
- `architecture/server-inventory.md` (ilk tablo)
- `architecture/architecture-decisions/architecture-decision-register.md` (bölüm 1 özet tablosu)

Kural: bir servisin sunucusu (`hostedOn`) yalnızca hizmet kaydından alınır. Kayıtta yoksa üçlü yazılmaz ve bu bir bulgudur.

## 3. Yeterlilik soruları

| Dosya | Soru |
| --- | --- |
| `queries/cq01-host-ports.rq` | Hangi servisler host'a port açıyor? Hangi IP ve portta? |
| `queries/cq02-services-by-server.rq` | Her mantıksal sunucuda hangi servisler var? |
| `queries/cq03-network-isolation.rq` | Hangi servisler internal bir ağa bağlı? Birden fazla ağa bağlı olanlar nedir? |
| `queries/cq04-persistent-volumes.rq` | Hangi servis hangi volume'u bağlıyor? |
| `queries/cq05-pending-adrs.rq` | Durumu APPROVED olmayan ADR'ler hangileri? |
| `queries/cq06-images.rq` | Hangi servis hangi imajı ve etiketi kullanıyor? |

## 4. Çalıştırma

Bağımlılıklar yalnızca `requirements.txt` içindeki iki pakettir (`rdflib`, `pyshacl`). Bunları depo dışında bir sanal ortama kurun; depoya sanal ortam yolu yazılmaz.

```bash
python -m venv <depo-disi-sanal-ortam>
<depo-disi-sanal-ortam>\Scripts\python.exe -m pip install -r architecture/ontology/requirements.txt
```

Üç betik (sanal ortamın Python'u ile):

```bash
<depo-disi-sanal-ortam>\Scripts\python.exe architecture/ontology/agents/extract.py
<depo-disi-sanal-ortam>\Scripts\python.exe architecture/ontology/agents/validate.py --baseline architecture/ontology/known-findings.json
<depo-disi-sanal-ortam>\Scripts\python.exe architecture/ontology/agents/query.py architecture/ontology/queries/cq01-host-ports.rq
```

Çıkarıcı, yalnızca standart kütüphaneyle çalışır; `--out` ile farklı bir hedef verilebilir. Aynı girdi iki kez çalıştırıldığında çıktı bayt bayt aynıdır.

Testler: `tests/phase_21/test_ontology.py`. Sanal ortamda tam çalışır; `rdflib` veya `pyshacl` yoksa `SKIP` satırı yazdırıp 0 ile çıkar.

## 5. Bulgular

`known-findings.json`, doğrulayıcının o anda bildirdiği ihlallerin kaydıdır. Her kayıt `{focus, shape, note}` biçimindedir; `note` yalnızca kaynak dosyada görülen nedeni tek cümlede söyler.

Mevcut iki bulgu:
- `sgai:service/database/postgres` (ServiceShape): kayıtta `postgres` servis adı geçmediği için `hostedOn` yazılmadı.
- `sgai:service/monitoring/prometheus` (ServiceShape): kayıtta prometheus için girdi yok.

Bir bulgu kapatılacaksa: kaynak dosya (ör. `service-registry.json`) ayrı bir fazda düzeltilir, çıkarım yeniden çalıştırılır, doğrulayıcı tekrar çalıştırılır ve baseline o zaman güncellenir. Veri veya kuralı değiştirerek ihlali gizlemek yasaktır. Doğrulayıcı baseline ile birebir eşleşmezse 1 ile çıkar; eklenen ve kaybolan çiftleri yazdırır.

## 6. Sınırlar

- Yalnızca yukarıdaki dört kaynak türü okunur (Compose dosyaları dahil); diğer dosyalar graf dışında kalır. Laboratuvar betikleri (`run.ps1`, `leaver.ps1`), LDIF ve FreeRADIUS dosyaları okunmaz.
- Laboratuvar `hostedOn` ilişkisi registry'den değil, `x-sgai-server` alanından gelir; bu alan laboratuvar standardının (`labs/README.md`) parçasıdır.
- Markdown tablo ve Compose alt kümesi ayrıştırması sabit kurallara dayanır; biçim değişirse satır atlanır ve stderr'de bildirilir. Tahmin yapılmaz.
- Sunucu → modül eşlemesi, envanterde açıkça yazılmadığı için üretilmez; modül bireyleri (`sgai:M1` … `sgai:AI`) tanımlıdır, ama hiçbir sunucuya bağlı değildir.
- Çalışma zamanı, sağlık, doğrulama etiketi ve gerçek ağ kontrolleri bu grafiğin kapsamı dışındadır.
- Bu bir kanıt belgesi değildir: grafikte görünen bir servis, çalıştığı anlamına gelmez.
