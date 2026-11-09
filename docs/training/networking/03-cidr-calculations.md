# CIDR Calculations

**Konu ve kavramlar:** `/24`, ilk 24 bitin network olduğunu belirtir; mask `255.255.255.0`, kullanılabilir host sayısı 254’tür. CIDR kapasiteyi ve broadcast sınırını belirler.

**Komutlar:** PowerShell `python network/tools/validate_network_plan.py`; Ubuntu `python3 network/tools/validate_network_plan.py --json`. Araç yalnız tasarım JSON’unu hesaplar.

**Güvenlik ve alıştırma:** Çakışan subnet routing hatası ve veri sızıntısı doğurabilir. Planın `/24` ağlarını değiştirip geçersiz kopyada overlap hatasını gözlemleyin; ana planı değiştirmeyin.
