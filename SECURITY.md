# Xavfsizlik modeli

## Hozir implementatsiya qilingan

- PBKDF2-SHA256 password hashing + random salt
- JWT expiry
- RBAC: 6 rol
- brigada foydalanuvchisi faqat o‘z brigadasi vizovlarini oladi
- DPM operatori faqat o‘z DPMiga yo‘naltirilgan vizovlarni oladi
- TV alohida privacy-safe serializer/endpoint
- status state-machine serverda tekshiriladi
- audit log
- backend portini compose tashqariga ochmaslik
- WebSocket token bilan autentifikatsiya

## Productiondan oldin majburiy

- demo seedni o‘chirish (`SEED_DEMO=false`)
- 32+ bayt random `SECRET_KEY`
- kuchli PostgreSQL paroli
- HTTPS/TLS
- tashkilot SSO/OIDC yoki markazlashgan IAM
- MFA (admin/dispatcher uchun ayniqsa)
- admin IP/VPN policy
- login rate limiting / brute-force protection
- SIEM/log monitoring
- database encryption-at-rest va encrypted backup
- maxfiy ma’lumotlarga retention policy
- audit logni o‘chirilmaydigan tashqi storagega replikatsiya
- penetration test va threat model
- GPS privacy policy
- mobil qurilma yo‘qolganida remote revoke/device management

## TV privacy

TV endpointda bemorning identifikatsion ma’lumotlari mavjud emas. Bu frontenddagi yashirishga emas, server response dizayniga asoslangan.
