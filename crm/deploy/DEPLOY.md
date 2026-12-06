# Serverga chiqarish (Ubuntu 24.04 VPS)

Bitta server ikkalasini beradi: do'kon sayti (`imaxmobile.uz`) va CRM (`crm.imaxmobile.uz`).
Domen nomlarini o'zingiznikiga almashtiring. Hamma buyruqlar serverda, `sudo` huquqi bor foydalanuvchidan.

> **Qonun:** mijozlarning ism va telefonlari shaxsiy ma'lumot. O'zbekistonda ular O'zbekiston hududidagi
> serverda saqlanishi talab qilinadi, shuning uchun VPS'ni mahalliy provayderdan oling. Aniq talablarni yurist bilan tekshiring.

## 0. Kerak bo'ladi

- VPS: 1–2 vCPU, 2 GB RAM, 20+ GB disk, Ubuntu 24.04
- Domen va DNS: `imaxmobile.uz`, `www.imaxmobile.uz`, `crm.imaxmobile.uz` → server IP manzili (A yozuvlari)
- Telegram bot (ixtiyoriy, lekin tavsiya): @BotFather → `/newbot` → token. Botni sotuvchilar guruhiga qo'shing.

## 1. Server tayyorlash

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-venv python3-dev postgresql nginx certbot python3-certbot-nginx git ufw
sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw enable

sudo adduser --system --group --home /srv/imax imax
sudo usermod -aG www-data imax
```

## 2. Baza (PostgreSQL)

```bash
sudo -u postgres psql -c "CREATE USER imax WITH PASSWORD 'KUCHLI-PAROL';"
sudo -u postgres psql -c "CREATE DATABASE imax_crm OWNER imax;"
```

## 3. Kod va kutubxonalar

```bash
sudo -u imax git clone https://github.com/BerL1n08/imax-mobile.git /srv/imax/app
sudo -u imax python3 -m venv /srv/imax/venv
sudo -u imax /srv/imax/venv/bin/pip install -r /srv/imax/app/crm/requirements.txt
sudo -u imax mkdir -p /srv/imax/media /srv/imax/backups
```

## 4. Sozlamalar (.env)

```bash
cd /srv/imax/app/crm
sudo -u imax cp .env.example .env
sudo -u imax nano .env
```

To'ldiring:
- `DJANGO_SECRET_KEY` — yangi kalit: `/srv/imax/venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))"`
- `DATABASE_URL` — 2-qadamdagi parol bilan
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — guruh ID sini bilish uchun botga guruhda biror xabar yozing va
  `https://api.telegram.org/bot<TOKEN>/getUpdates` ni oching (`"chat":{"id":-100...}`)

```bash
sudo chmod 600 .env
```

## 5. Bazani yaratish va admin

```bash
cd /srv/imax/app/crm
sudo -u imax /srv/imax/venv/bin/python manage.py migrate
sudo -u imax /srv/imax/venv/bin/python manage.py collectstatic --noinput
sudo -u imax /srv/imax/venv/bin/python manage.py createsuperuser
sudo -u imax /srv/imax/venv/bin/python manage.py check --deploy
sudo -u imax /srv/imax/venv/bin/python manage.py test_telegram   # guruhga sinov xabari keladi
```

`seed_demo` ni serverda **ishga tushirmang** — u soxta ma'lumot yaratadi.

## 6. Gunicorn va nginx

```bash
sudo cp /srv/imax/app/crm/deploy/imax-crm.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now imax-crm
sudo systemctl status imax-crm

sudo cp /srv/imax/app/crm/deploy/nginx.conf /etc/nginx/sites-available/imax
sudo ln -s /etc/nginx/sites-available/imax /etc/nginx/sites-enabled/imax
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

sudo certbot --nginx -d imaxmobile.uz -d www.imaxmobile.uz -d crm.imaxmobile.uz
```

## 7. Saytni CRMga ulash

`/srv/imax/app/index.html` dagi qatorni o'zgartiring (yoki kompyuteringizda o'zgartirib, git orqali yuboring):

```html
<meta name="imax-crm" content="https://crm.imaxmobile.uz">
```

## 8. Zaxira nusxa (har kuni)

```bash
sudo apt install -y cron
sudo -u imax crontab -e
# qo'shing:
0 3 * * * /srv/imax/app/crm/deploy/backup.sh >> /srv/imax/backups/backup.log 2>&1
```

Muhim: nusxalarni vaqti-vaqti bilan **boshqa joyga** ham ko'chiring (server butunlay ishdan chiqsa).

Nusxadan tiklash:

```bash
pg_restore --clean --no-owner -d "$DATABASE_URL" /srv/imax/backups/db_YYYY-MM-DD_HHMM.dump
```

## 9. Haqiqiy ishga tayyorlash

1. Admin panel → kategoriyalar va haqiqiy mahsulotlar (narx, tannarx, qoldiq, rasm).
2. Xodimlarga akkaunt oching va rolga biriktiring (Users → Groups: Admin / Sotuvchi / Omborchi).
3. Saytdan sinov ariza yuboring → Telegramga xabar kelganini va CRMda paydo bo'lganini tekshiring.

## Yangilash (kod o'zgarganda)

```bash
cd /srv/imax/app && sudo -u imax git pull
sudo -u imax /srv/imax/venv/bin/pip install -r crm/requirements.txt
cd crm && sudo -u imax /srv/imax/venv/bin/python manage.py migrate
sudo -u imax /srv/imax/venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart imax-crm
```
