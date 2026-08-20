# Tayyorlik holati — v1.0

## Kod darajasida yakunlangan

- Backend API
- PostgreSQL ORM modeli
- JWT/RBAC
- Dispetcher PWA
- Brigada workflow
- DPM workflow
- TV privacy-safe monitoring
- GPS API/history/xarita
- Klinik karta
- Timeline
- KPI analytics
- CSV eksport
- Audit log
- PWA manifest/cache
- Flutter brigada klient source
- Offline status queue
- Docker Compose
- Nginx reverse proxy
- Backup script
- Integration workflow test

## Real serverga chiqish uchun tashqi parametrlar kerak bo‘ladi

Kodga emas, infratuzilmaga tegishli:

- server/VPS yoki tashkilot server IP
- domen (ixtiyoriy, production HTTPS uchun tavsiya)
- TLS sertifikat yoki reverse proxy
- real brigadalar ro‘yxati
- real DPM ro‘yxati
- haqiqiy foydalanuvchilar va rollar
- tashkilotning security/retention talablari

Shular berilganda kodni qayta yozish shart emas; konfiguratsiya va import/seed orqali productionga moslanadi.
