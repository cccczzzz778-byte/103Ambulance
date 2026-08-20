# Deployment

## Lokal / pilot

1. Docker Desktop o‘rnating.
2. `.env.example` ni `.env` qilib nusxalang.
3. Secret/parollarni almashtiring.
4. `docker compose up -d --build`.
5. `http://SERVER_IP:8080`.

## Mahalliy tarmoq

Windows Firewall/Linux firewallda faqat 8080 (yoki reverse proxy 443) ni kerakli subnet uchun oching. PostgreSQL porti hostga expose qilinmagan.

## HTTPS production

DNS: `103.example.uz -> server IP`

Reverse proxy 443 portda TLS terminate qiladi va ichkarida `web:80` yoki host `localhost:8080` ga uzatadi. WebSocket `Upgrade` headerlari saqlanishi kerak.

## Backup

`scripts/backup.sh` PostgreSQL dump yaratadi. Productionda bu cron orqali shifrlangan alohida storagega ko‘chirilishi kerak.

## Restore

```bash
gunzip -c backup.sql.gz | docker compose exec -T db psql -U emergency -d emergency103
```

Production restore mashqi muntazam tekshirilishi kerak.
