# Network Segmentation ve Zero Trust

**Konu ve kavramlar:** Segmentation ağları göreve göre ayırır. Zero Trust, konuma güvenmek yerine açık kimlik, yetki ve doğrulama ister. Bu şirket için Guest, DMZ, Database ve Management ayrımı kritiktir.

**Komutlar:** PowerShell `Get-NetRoute`; Ubuntu `ip route`. Komutlar segmentleri değiştirmez, yalnız mevcut yolu gösterir.

**Güvenlik ve alıştırma:** “Aynı ağda” erişim izni değildir. Firewall tablosundan AI→Database için minimum kuralı bulun ve Guest→Corporate akışının neden yasak olduğunu açıklayın.
