# Reverse Proxy Fundamentals
Proxy Host, request ID ve timeout gibi verileri backend’e iletir; backend yalnız onaylı internal servistir. Ubuntu: `cat web/nginx/snippets/proxy-headers.conf`; PowerShell: `Get-Content web/nginx/snippets/proxy-headers.conf`. Alıştırma: DB’nin neden upstream olmadığını bulun. Güvenlik: client forwarded header’larına doğrudan güvenilmez.
