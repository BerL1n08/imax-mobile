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

Saytdagi "Ariza qoldiring" formasi `POST /api/leads/` ga yuboradi (manzil `index.html`dagi `data-api` atributida).
Savatdagi mahsulotlar ham birga keladi va CRMdagi mahsulotlarga `site_id` (saytdagi `PRODUCTS[].id`) orqali bog'lanadi.

Himoya: faqat `CRM_SITE_ORIGINS`dagi saytlardan qabul qilinadi, bitta IP dan 10 daqiqada 5 ta ariza, bot-tuzoq maydoni, maydon uzunligi cheklangan.

## Serverga chiqarish (production)

Muhit o'zgaruvchilari:

```
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=<uzun tasodifiy kalit>
DJANGO_ALLOWED_HOSTS=crm.imaxmobile.uz
CRM_SITE_ORIGINS=https://imaxmobile.uz
```

So'ng `python manage.py collectstatic`, gunicorn/waitress + nginx, HTTPS. Saytdagi `data-api`ni yangi manzilga almashtiring.
Ko'p xodim bir vaqtda ishlaydigan bo'lsa, `config/settings.py`dagi `DATABASES`ni PostgreSQLga o'tkazing.

## Testlar

```powershell
..\venv\Scripts\python.exe manage.py test core
```
