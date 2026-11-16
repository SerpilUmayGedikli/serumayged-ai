# SGAI-WEB01 Corporate Landing Page Design

> **Historical (Phase 04).** This describes the original static landing page. It was superseded by the operations portal (Phases 19, 21.2 and 21.3); current behaviour, sections and tests: `docs/operations/phase-21-frontend-implementation.md` and `docs/testing/phase-21-frontend-validation.md`.

## Amaç

SGAI-WEB01 için kurumsal görünümlü fakat tamamen statik bir LAB landing page tasarlamaktır. Sayfa, çalışan altyapı veya backend olduğu iddiasında bulunmaz.

## Sorunun nedeni ve çözümü

Önceki `index.html` tek satırlık, yalnız yapısal HTML içeriyordu; CSS dosyası, stylesheet bağlantısı ve JavaScript bulunmuyordu. Bu nedenle tarayıcı sistem varsayılan serif stiliyle görüntülüyordu. Nginx document root ve Compose mount doğruydu: hosttaki `web/nginx/html/`, container’da `/usr/share/nginx/html/` olur. Yeni `html/assets/site.css` ve `html/assets/site.js`, mutlak `/assets/...` yollarıyla aynı mount altında sunulacaktır.

## Tasarım kararları

Koyu navy zemin, cyan/soft-blue vurgular, system-font fallback, CSS Grid kartları ve hassas gölgeler kullanılır. Harici font, CDN, resim, framework veya backend çağrısı yoktur. Hero, altyapı kartları, mimari katmanlar, LAB status ve footer içerir. Kartlardaki durum etiketleri `PLANNED`, `DESIGNED` veya `LAB` şeklindedir.

## Erişilebilirlik ve responsive davranış

Semantic `header`, `nav`, `main`, `section`, `article`, `footer` kullanılır. Skip link, görünür keyboard focus, menü için `aria-expanded`, mobile navigation ve `prefers-reduced-motion` desteği vardır. 760px altında kartlar tek kolona iner ve menu düğmesi açılır. Kontrastlı metin/vurgu renkleri seçilmiştir.

## Güvenlik sınırı

Nginx default host rejection, hidden-file engeli, CSP, TLS placeholder, `app`/`api` için 503 ve Compose tasarımı değiştirilmemiştir. CSS/JS aynı-origin kaynaklardır ve mevcut CSP `default-src 'self'` ile uyumludur. Nginx ya da Docker çalıştırılmamıştır.
