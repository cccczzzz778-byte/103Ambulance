# Arxitektura

```text
Android / iPhone PWA          Flutter Brigade
          |                         |
          +----------- HTTPS ------+
                       |
                  Nginx/Web
                   /      \
                static    /api + /ws
                          |
                       FastAPI
                    /      |      \
              PostgreSQL  JWT   WebSocket
                  |         |       |
           audit + calls  RBAC   real-time
                  |
       GPS / clinical / timeline
```

## Domain modellar

- `users`: login, role, brigade_id/facility_id
- `brigades`: mashina, stansiya, status, oxirgi GPS
- `facilities`: DPM katalogi
- `emergency_calls`: vizov markaziy yozuvi
- `call_events`: har bir statusning immutable-ish timeline yozuvi
- `clinical_data`: klinik ko‘rsatkichlar
- `gps_points`: brigada tracking tarixi
- `audit_logs`: muhim amallar logi

## Status state machine

```text
NEW
  -> ASSIGNED
  -> CANCELLED
ASSIGNED -> EN_ROUTE -> ARRIVED -> PATIENT_ACCEPTED -> TO_FACILITY -> HANDED_OVER -> COMPLETED
```

Noto‘g‘ri sakrash (masalan NEW -> COMPLETED) backend tomonidan bloklanadi.

## Scale-out yo‘li

Bir serverdan viloyat miqyosiga o‘tganda:

1. PostgreSQL managed/HA
2. Redis Pub/Sub orqali WebSocket fanout
3. bir nechta backend replica
4. object storage (agar foto/fayl qo‘shilsa)
5. centralized logging + metrics
6. push notification gateway
7. GIS/geocoding service
8. backup + DR region
