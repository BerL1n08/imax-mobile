# IMax Mobile CRM

Do'kon uchun CRM: lidlar (saytdan kelgan arizalar), mijozlar, mahsulotlar va ombor, buyurtmalar, xodim rollari va savdo hisoboti.
Texnologiya: **Django 5.2 + SQLite** (keyinchalik PostgreSQL).

## Ishga tushirish (Windows, PowerShell)

Loyiha papkasida (`IMax mobile`):

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r crm\requirements.txt
cd crm
..\venv\Scripts\python.exe manage.py migrate
..\venv\Scripts\python.exe manage.py createsuperuser
..\venv\Scripts\python.exe manage.py runserver
```

Brauzerda: http://127.0.0.1:8000 (CRM), http://127.0.0.1:8000/admin/ (admin panel).

### Demo ma'lumotlar

```powershell
..\venv\Scripts\python.exe manage.py seed_demo          # bo'sh bazaga
..\venv\Scripts\python.exe manage.py seed_demo --reset  # tozalab, qaytadan
```

Demo xodimlar `sotuvchi`, `omborchi`, `menejer`. Ularning paroli `core/management/commands/seed_demo.py` faylidagi `DEMO_PASSWORD`da.
**Haqiqiy ishga o'tishdan oldin demo xodimlarni o'chiring yoki parollarini almashtiring.**

## Bo'limlar

| Bo'lim | Nima qiladi |
|---|---|
| Bosh sahifa | Bugungi/oylik savdo, sof foyda, 14 kunlik grafik, top mahsulotlar, kam qolgan tovarlar |
| Lidlar | Saytdagi formadan (savat bilan) kelgan arizalar; bir tugma bilan mijoz va buyurtmaga aylanadi |
| Buyurtmalar | Holat: Yangi → Tasdiqlandi → Yetkazilmoqda → Yakunlandi / Bekor. To'lov turi, chegirma |
| Mijozlar | Telefon bo'yicha yagona baza, xaridlar tarixi, jami xarid summasi |
| Mahsulotlar | Narx, tannarx, qoldiq, minimal qoldiq ogohlantirishi |

**Ombor qoldig'i:** buyurtma "Tasdiqlandi" (yoki undan keyingi holat) bo'lganda mahsulotlar ombordan ayiriladi,
"Bekor qilindi" yoki "Yangi"ga qaytarilganda omborga qaytadi.

## Rollar

Rollar `migrate`dan keyin o'zi yaratiladi (`core/roles.py`). Xodimni rolga admin paneldagi **Users → Groups** orqali biriktiring.

| Rol | Huquqlar |
|---|---|
| Admin | Hammasi |
| Sotuvchi | Lidlar, mijozlar, buyurtmalar; mahsulotlarni faqat ko'radi |
| Omborchi | Mahsulotlar va kategoriyalar; buyurtmalarni faqat ko'radi; mijozlarni ko'rmaydi |

Admin panelga kirish uchun xodimda `is_staff` belgisi bo'lishi kerak.

## Do'kon sayti bilan bog'lanish

CRM manzili saytning `index.html` faylidagi `<meta name="imax-crm" content="...">` qatorida.

- **Mahsulotlar:** sayt katalogni `GET /api/products/` dan oladi. CRMda narx, eski narx, rasm, "Yangi" belgisi
  yoki qoldiq o'zgarsa, saytda ham o'zgaradi (1 daqiqagacha kesh). Qoldig'i 0 bo'lgan mahsulot "Sotuvda yo'q" bo'lib ko'rinadi.
  "Saytda ko'rsatish" belgisi olib tashlangan mahsulot saytda chiqmaydi. CRM ishlamay qolsa, sayt `main.js`dagi zaxira ro'yxat bilan ochiladi.
- **Arizalar:** "Ariza qoldiring" formasi savat bilan birga `POST /api/leads/` ga yuboradi.
  Himoya: faqat `CRM_SITE_ORIGINS`dagi saytlardan, bitta IP dan 10 daqiqada 5 ta ariza, bot-tuzoq maydoni.
- **Telegram:** `.env`da `TELEGRAM_BOT_TOKEN` va `TELEGRAM_CHAT_ID` bo'lsa, har bir yangi ariza guruhga keladi.
  Tekshirish: `python manage.py test_telegram`.

Saytda yangi kategoriya filtri kerak bo'lsa, `index.html`dagi tugmalarga CRMdagi kategoriya kodini (`slug`) qo'shing.

## Serverga chiqarish

Qadamma-qadam qo'llanma: [deploy/DEPLOY.md](deploy/DEPLOY.md) — PostgreSQL, gunicorn, nginx, HTTPS, har kungi zaxira nusxa.
Sozlamalar namunasi: [.env.example](.env.example).

## Testlar

```powershell
..\venv\Scripts\python.exe manage.py test core
```
