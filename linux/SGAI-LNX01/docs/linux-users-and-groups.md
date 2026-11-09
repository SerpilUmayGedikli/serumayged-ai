# Linux Users and Groups

## Amaç

Kullanıcı, grup ve least privilege kavramlarını gerçek hesap oluşturmadan öğretir.

## Teknik açıklama ve şirket ihtiyacı

Linux kimlikleri UID/GID ile yönetilir; grup üyeliği dosya ve servis yetkilerini sınırlar. Ayrı `sgai_admin`, `sgai_devops`, `sgai_ai`, `sgai_monitor` rollerinin planlanması görev ayrılığı ve denetim sağlar.

## Komutlar ve beklenen çıktı

```bash
bash users/user-management.sh validate sgai_devops
bash users/user-management.sh propose-user sgai_devops
bash users/group-management.sh propose-membership sgai_devops sgai_devops
```

İlk komut `valid`, diğerleri `DRY-RUN` çıktısı üretir. `apply-user NAME --confirm` durum değiştirir ve ayrıca kullanıcı onayı gerektirir.

## Hatalar, çözüm ve güvenlik

Geçersiz isim reddedilir, mevcut hesap yaratılmaz. Parola hardcode edilmez, sudoers ve mevcut kullanıcının grupları değiştirilmez. Hesap silme veya parola reset bu araçların kapsamı dışındadır.

## WSL2 farkı

WSL kullanıcıları Windows kimliğiyle bütünleşebilir; laboratuvar hesabı production IAM değildir. VM/fiziksel sunucuda merkezi identity, MFA, sudo policy ve lifecycle yönetimi ayrıca uygulanır.
