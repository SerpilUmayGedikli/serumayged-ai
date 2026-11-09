# Nginx Configuration
Ana dosya HTTP ayarını, `conf.d` server blockları, `snippets` ortak politikayı içerir. Ubuntu: `bash web/tools/web-check.sh --test` yalnız Nginx varsa syntax doğrular; PowerShell: `./web/tools/web-check.ps1 -Mode test`. Alıştırma: configte gzip ve timeout bulun. Güvenlik: `nginx -t` bile gerçek binary yoksa başarılı sayılmaz.
