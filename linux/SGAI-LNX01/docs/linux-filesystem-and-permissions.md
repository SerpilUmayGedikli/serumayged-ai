# Linux Filesystem and Permissions

## Amaç

`lab-filesystem/` içinde chmod, ownership kavramları, umask, setgid, sticky bit ve ACL girişini güvenle göstermek.

## Teknik açıklama ve şirket ihtiyacı

`rwx` owner/group/other için erişim belirler; numeric (`644`) ve symbolic (`u=rw,g=r,o=r`) gösterimler eşdeğerdir. `chown` owner, `chgrp` group değiştirir; bu laboratuvar bunları gerçek sahiplik değiştirmeden açıklar. Dosya hakları veri sızıntısını ve hatalı değişikliği önler.

## Komutlar ve beklenen çıktı

```bash
bash users/permissions-lab.sh
stat -c '%A %a %U:%G %n' lab-filesystem/*
```

644 belge, 755 çalıştırılabilir içerik, 750 ekip dizini, 700 özel içerik, 2770 setgid ekip dizini, 1777 sticky paylaşım alanını gösterir. Windows altındaki proje yolu WSL’de `drvfs`/9p olarak mount edilmişse `chmod` komutu yürür fakat POSIX bitleri kalıcı görünmeyebilir; gerçek mode doğrulaması Linux ext4 dosya sistemindeki bir lab yolunda yapılmalıdır.

## Hatalar, çözüm ve güvenlik

`chmod -R` veya `chown -R` gerçek sistem dizinlerinde kullanılmamalıdır. ACL için `getfacl`/`setfacl` yoksa kurulum önerisi verilir ama paket kurulmaz. Geniş `777` hakları çoğu üretim verisi için yanlıştır.

## WSL2 farkı

Linux filesystem’i içindeki izinler en tutarlı davranır; `/mnt/c` altında Windows ACL’leri farklı sonuç verebilir. VM/fiziksel sunucuda disk mount, backup ve ownership politikası bağımsızdır.
