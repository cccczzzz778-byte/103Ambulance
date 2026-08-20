# 103 Emergency Control — FULL v1.0

Shoshilinch tibbiy yordam chaqiruvlarini real vaqt rejimida boshqarish uchun mobil + kompyuter + TV tizimi.

## Nima ishlaydi

- bemordan tushgan vizovni ro‘yxatdan o‘tkazish;
- ustuvorlik (1–5), manzil, tuman, telefon va shikoyatni qayd qilish;
- bo‘sh brigadani biriktirish;
- `Yangi → Biriktirildi → Yo‘lga chiqdi → Bemor yonida → Bemor qabul qilindi → DPMga ketmoqda → DPMga topshirildi → Yakunlandi` workflow;
- har bir bosqichning server vaqti bilan alohida tarixini saqlash;
- bemorning dastlabki tashxisi va klinik ko‘rsatkichlari (AB, puls, SpO₂, harorat, nafas, glyukoza, ko‘rsatilgan yordam, dorilar);
- bemor olib boriladigan DPMni tanlash;
- DPM operatori kelayotgan bemorni ko‘rishi va qabul/topshirish holatini tasdiqlashi;
- brigada GPS koordinatalari va GPS tarixini saqlash;
- real-time WebSocket yangilanishlari;
- dispetcher web panel;
- PWA: Android/Windows/macOS brauzeridan ilova sifatida o‘rnatish mumkin;
- TV monitoring paneli (bemor F.I.Sh., telefon va aniq manzil serverning TV endpointiga umuman uzatilmaydi);
- rahbariyat KPI/analitika paneli;
- CSV hisobot eksporti;
- JWT autentifikatsiya;
- 6 ta rol va RBAC;
- audit log;
- Flutter brigada klienti va offline status queue;
- PostgreSQL + Docker Compose.

## Rollar

| Rol | Vazifa |
|---|---|
| `super_admin` | To‘liq boshqaruv, foydalanuvchi yaratish, audit |
| `dispatcher` | Vizov yaratish, brigada biriktirish, monitoring |
| `brigade` | Faqat o‘z brigadasi vizovlari, klinik karta, GPS/status |
| `facility_operator` | Faqat o‘z DPMiga kelayotgan bemorlar |
| `management` | O‘qish, monitoring, KPI, audit (o‘zgartirishsiz) |
| `tv` | Faqat maxfiy ma’lumotlarsiz TV API |

## 1. Eng tez ishga tushirish — Docker

Kompyuterga Docker Desktop o‘rnating. Loyiha papkasida:

### Windows

`start_windows.bat` ni ishga tushiring.

### Terminal

```bash
cp .env.example .env
# .env ichidagi SECRET_KEY va POSTGRES_PASSWORD ni almashtiring
docker compose up -d --build
```

Brauzer:

- Asosiy tizim: `http://localhost:8080`
- TV panel: `http://localhost:8080/tv.html`
- Backend health: `http://localhost:8080/api/v1/...` (web proxy orqali)
- To‘g‘ridan-to‘g‘ri backend container tashqariga ochilmagan.

## 2. Demo loginlar

Faqat `SEED_DEMO=true` bo‘lganda yaratiladi:

| Login | Parol | Rol |
|---|---|---|
| `admin` | `Admin103!` | Super admin |
| `dispatcher` | `Dispatch103!` | Dispetcher |
| `brigade01` | `Brigade103!` | 01-brigada |
| `dpm1` | `Dpm103!` | DPM operator |
| `manager` | `Manager103!` | Rahbariyat |
| `tv` | `Tv103!` | TV |

**Productionga chiqishdan oldin** `SEED_DEMO=false` qiling va standart parollardan foydalanmang.

## 3. Production konfiguratsiya

`.env.example` dan `.env` yarating:

```env
APP_ENV=production
POSTGRES_DB=emergency103
POSTGRES_USER=emergency
POSTGRES_PASSWORD=UZUN_RANDOM_PAROL
SECRET_KEY=KAMIDA_32_BAYTLIK_JUDA_UZUN_RANDOM_SECRET
ACCESS_TOKEN_MINUTES=480
CORS_ORIGINS=https://103.sizning-domeningiz.uz
SEED_DEMO=false
```

Internetga ochiladigan production muhitda 8080 port oldiga HTTPS reverse proxy (Caddy/Nginx/Traefik) qo‘yish shart.

## 4. Ishlash tartibi

1. Dispetcher yangi vizov yaratadi.
2. Tizim vizovga `NEW` beradi.
3. Dispetcher bo‘sh brigadani biriktiradi.
4. Brigada telefonidan `YO‘LGA CHIQDIM` bosadi.
5. GPS 15 soniyada serverga yuboriladi (native Flutter klientda).
6. Bemor manzilida `BEMORGA YETIB KELDIM`.
7. `BEMORNI QABUL QILDIM`.
8. Klinik karta to‘ldiriladi.
9. DPM tanlanadi va `DPMGA OLIB KETISH`.
10. DPM operatori bemor topshirilganini belgilaydi.
11. Vizov yakunlanadi va brigada avtomatik `AVAILABLE` bo‘ladi.

## 5. TV privacy

`/api/v1/tv` response tarkibida quyidagilar yo‘q:

- patient_name
- phone
- exact address
- klinik karta detallari

TVda faqat vizov raqami, tuman, tashxis/sabab, brigada, status, ustuvorlik va DPM ko‘rinadi.

## 6. Mobil

### PWA

`http(s)://server/` manzilini Android Chrome yoki desktop Chrome/Edge orqali oching va **Install app / Add to Home Screen** ni bosing. Interfeys telefon, kompyuter va planshetga moslashadi.

### Native Flutter brigada klienti

`mobile/` papkasiga qarang. GPS va offline status queue bor. Birinchi marta Android/iOS runner yaratish uchun:

```bash
cd mobile
flutter create .
flutter pub get
flutter run
```

## 7. Test

Backend unit/integration workflow testi:

```bash
cd backend
pip install -r requirements.txt
PYTHONPATH=. pytest -q
```

Paket tayyorlanganda testdan o‘tkazilgan workflow:

`login → call create → assign → EN_ROUTE → ARRIVED → PATIENT_ACCEPTED → clinical → TO_FACILITY → GPS → HANDED_OVER → COMPLETED → dashboard → TV privacy`

## 8. Muhim papkalar

```text
backend/app/        FastAPI backend
backend/tests/      workflow test
web/                responsive PWA + TV
mobile/             Flutter brigada klienti
deploy/nginx.conf   web/API/WebSocket reverse proxy
scripts/            backup va yordamchi scriptlar
```

## 9. API

Backend containerni lokal ravishda 8000 portga ochib ishga tushirsangiz Swagger avtomatik `/docs` da mavjud. Productionda API dokumentatsiyasini ichki tarmoqqa cheklash tavsiya etiladi.

## 10. Tibbiy production bo‘yicha ogohlantirish

Kod funksional MVP/production-base sifatida tayyorlangan, lekin real bemor ma’lumotlari bilan ishlashdan oldin tashkilotning axborot xavfsizligi talablari, O‘zbekistonning shaxsga doir ma’lumotlar va tibbiy sir bo‘yicha amaldagi talablari, server joylashuvi, zaxira nusxa, audit retention, foydalanuvchi provisioning/deprovisioning va penetratsion test alohida tasdiqlanishi kerak. AI funksiyasi bu v1.0 paketiga klinik qaror chiqaruvchi modul sifatida qo‘shilmagan.
