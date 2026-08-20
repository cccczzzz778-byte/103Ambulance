# Database modeli

## `emergency_calls`
Vizovning markaziy yozuvi: bemor, manzil, shikoyat, ustuvorlik, joriy status, brigada, DPM, yaratilgan/yakunlangan vaqt.

## `call_events`
Har bir status o‘zgarishi alohida qator bo‘lib yoziladi. Shu jadvaldan javob vaqti/KPI hisoblanadi.

## `clinical_data`
Bitta vizovga bitta klinik karta: dastlabki tashxis, AB, puls, SpO₂, harorat, nafas, glyukoza, yordam va dorilar.

## `gps_points`
Brigadaning vaqt bo‘yicha GPS nuqtalari. `brigades` jadvalida tezkor xarita uchun oxirgi koordinata ham saqlanadi.

## `users`
RBAC foydalanuvchilari. Brigada user `brigade_id`, DPM operator `facility_id` orqali scope qilinadi.

## `audit_logs`
Login, vizov yaratish, brigada biriktirish, status va klinik karta kabi muhim amallar.
