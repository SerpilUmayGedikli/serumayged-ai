# Virtual Hosts and Server Blocks
Server block Host adına göre istek seçer. `web` statik içerik, `app`/`api` placeholder 503, bilinmeyen host default 444 döner. Ubuntu: `grep server_name web/nginx/conf.d/*.conf`; PowerShell: `Select-String server_name web/nginx/conf.d/*.conf`. Alıştırma: duplicate name eklemeyin. Güvenlik: DNS kaydı oluşturulmaz.
