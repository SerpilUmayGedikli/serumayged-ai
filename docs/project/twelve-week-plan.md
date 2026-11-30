# 12 Haftalık Uygulama Planı (SERUMAYGED AI Technologies)

Durum: **Onaylandı (sahip, 2026-11-18). Plan, mimari sırayı haftalara böler.** Bu bir planlama belgesidir; hiçbir hafta tamamlanmış sayılmaz. Gerçek ilerleme `docs/project/master-execution-tracker.md` içinde izlenir.

Kaynak: `CLAUDE.md` bölüm 10 (aşama sırası) ve `docs/project/project-status.md`. Her hafta yaklaşık 4 prompt içerir. Bir hafta çıkış kriteri geçilmeden kapanmaz; ertelenen iş bir sonraki haftaya geçer, tampon hafta 11 bu nedenle vardır.

## Planlama ilkeleri

1. **Bağımlılık sırası:** Alarm zinciri PostgreSQL exporter ve Prometheus'a; VPN FreeRADIUS'a dayanır. Kimlik ve izleme VPN'den önce gelir.
2. **Yedek önce:** Veri veya AI yükü genişletilmeden önce yedek ve geri yükleme kanıtlanır.
3. **Kaynak kapısı:** Ağır işlerde boş RAM ≥ 1536 MiB (laboratuvar standardı) ölçülür. Tek ağır profil aynı anda çalışır.
4. **Onay kapıları:** ADR-P21-010, 011, 013; WEB01 ve DB01 runtime onayları. Kararlar, ilgili haftadan önce verilmelidir.
5. **Dürüstlük:** Her haftanın sonunda yalnızca kanıtlanan durum etiketi yazılır (`CLAUDE.md` bölüm 7).

## Hafta tablosu

| Hafta | Tema | İşler (≈4 prompt) | Çıkış kriteri |
| --- | --- | --- | --- |
| 1 | İzleme kapanışı | Faz 21.29 (SHACL bulgularını kapat; `known-findings` boş); Faz 21.26 Bölüm 1 ve 2 (Loki 24 saat silme, 22:00 sonrası) | Ontoloji baseline `[]`; Loki silme kanıtı ya da açık `NOT_OBSERVED` |
| 2 | Kimlik (M4) | Faz 21.30 A ve B (OpenLDAP + FreeRADIUS, leaver süreci); ADR-P21-013 kararı | Senaryoların çoğu PASS; leaver kanıtı; kapsam dışı senaryolar açıkça yazılır |
| 3 | Alarm zinciri (M8, M5) | Faz 21.31 A ve B (PostgreSQL down → e-posta, çözülme bildirimi); Prometheus `/metrics` doğrulaması | Tespit, bildirim ve çözülme süreleri ölçülmüş |
| 4 | VPN ve firewall (M3) | Faz 21.32 A ve B (WireGuard + nftables, peer iptali); OPNsense tasarımı ile tutarlılık kontrolü | Yalnızca VPN üzerinden DB erişimi; web ve doğrudan erişim düşer |
| 5 | Yedekleme | ADR-P21-010 ve 011 kararları; Restic politika testi; DR tatbikatının ikinci koşusu | Yedek ve geri yükleme kanıtı; bağımsız hedef olmadığı açıkça yazılır |
| 6 | Web (WEB01) | Faz 21.13 kapısının yeniden değerlendirilmesi; `nginx -t` (onay gerekir); Host başlığı düzeltmesi | WEB01 için onay kararı; onay yoksa `AWAITING_APPROVAL` |
| 7 | Veritabanı sağlamlaştırma (DB01) | PostgreSQL rol ve yetki runtime testi; bağlantı güvenliği; yedek ve izleme entegrasyonu | Yetki senaryoları PASS; DB01 onay kararı |
| 8 | E-posta (M5 tamamlama) | Postfix/Dovecot küçük laboratuvar ya da tasarım genişletme; Mailpit sınırı ayrılır | Gönderim ve iletim senaryoları, ya da `DESIGNED` olarak korunur |
| 9 | Linux ve otomasyon | Faz 21.21 toolkit'in WSL2 üzerinde gerçek çalıştırılması; ShellCheck; SGAI-AUTO01 kontrol düğümü | ShellCheck ve toolkit kanıtı; `NOT_RUN` kalmaz |
| 10 | AI altyapısı (M9'un ilk adımı) | FastAPI + Qdrant laboratuvarı; küçük model ve VRAM sınırı testi | Sentetik model servis kanıtı; GPU ölçümü |
| 11 | Kubernetes ve tampon | k3s/k3d kararı (RAM kapısı); ayrılmadıysa tampon | Kaynak uygunsa küçük küme kanıtı; değilse `BLOCKED_RESOURCE_LIMIT` |
| 12 | Kapanış | Kurumsal güvenlik belgeleri; entegrasyon ve arıza senaryosu; REL-01..07 yayın kontrolü; final rapor | Tracker tutarlı; final rapor ve yayın hazırlığı |

## Kapsam dışı ve sınırlar

- Hafta 10 ve 11 gerçek donanıma bağlıdır. RAM ölçümü yetersizse bu haftalar `BLOCKED` olarak kapanır ve plan kısalır.
- Gerçek üretim dağıtımı, gerçek kullanıcı verisi, sertifika iddiası bu planın kapsamı dışındadır.
- Yedek laboratuvarda aynı konakta tutulur; bağımsız yedek sayılmaz.

## Güncelleme kuralı

Hafta sayısı, sırası veya kapsam değişirse bu dosya önce güncellenir, sonra `CLAUDE.md` bölüm 10 ve tracker'daki plan satırı. Tamamlanan hafta çıkış kriterine göre işaretlenir; sözlü onay yetmez.
