# TLS and Certificates
Certificate identity/chain, private key gizlilik, CA güveni ve yenileme takibi TLS’in temelidir. Ubuntu: `openssl x509 -noout -dates -in CERT` yalnız mevcut bir sertifikayı okur; PowerShell: `Get-ChildItem Cert:` yerel store’u listeler. Alıştırma: TLS 1.2/1.3 politikasını inceleyin. Güvenlik: key/cert üretmek veya Git’e koymak yasaktır.
