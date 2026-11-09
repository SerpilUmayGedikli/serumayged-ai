# Network Troubleshooting

**Konu ve kavramlar:** Teşhis sırası interface → address → route → DNS → port → uygulamadır. Bu sıra yanlış katmanda değişiklik yapmayı önler.

**Komutlar:** PowerShell `./network/inventory/network-inventory.ps1`; Ubuntu `bash network/inventory/network-inventory.sh`. `--probe` isteğe bağlı DNS/gateway sorgusu yapar; varsayılan pasiftir.

**Güvenlik ve alıştırma:** Sır, gerçek IP veya kullanıcı bilgisi rapora eklemeyin. Hata varsa route/DNS değiştirmeyin; salt-okunur çıktıyı maskeleyerek inceleyin.
