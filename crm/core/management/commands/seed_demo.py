"""Demo ma'lumotlar: saytdagi 12 mahsulot, mijozlar, 2 oylik buyurtmalar, lidlar va 3 ta xodim.

Ishlatish:  python manage.py seed_demo          (bo'sh bazaga)
            python manage.py seed_demo --reset  (avval CRM jadvallarini tozalaydi)
"""
import random
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import Category, Customer, Lead, Order, OrderItem, Product
from core.roles import setup_roles

IMG = "https://images.unsplash.com/{}?auto=format&fit=crop&w=500&h=500&q=75"

CATEGORIES = [
    ("cases", "G'iloflar"), ("protection", "Himoya oynasi"), ("charging", "Quvvatlash"),
    ("audio", "Quloqchinlar"), ("car", "Avto"), ("wearables", "Soatlar"),
]

# Do'kon saytidagi (js/main.js) mahsulotlar bilan bir xil: site_id = saytdagi id
PRODUCTS = [
    # site_id, nomi, kategoriya, rasm, narx, eski narx, reyting, sharhlar, yangi
    (1, "iPhone 16 Pro Max uchun MagSafe g'ilof", "cases", "photo-1760443728263-e77345f61eb8", 249000, 349000, 4.9, 482, False),
    (2, "20W tez quvvatlagich (USB-C)", "charging", "photo-1583863788434-e58a36330cf0", 199000, 249000, 4.8, 368, False),
    (3, "USB-C kabel, to'qima (1.5 m)", "charging", "photo-1595756630452-736bc8ef3693", 99000, 149000, 4.7, 521, False),
    (4, "Simsiz quloqchinlar (ANC, HiFi Sound)", "audio", "photo-1572569511254-d8f925fe2cbb", 349000, 499000, 4.8, 674, False),
    (5, "Avtomobil ushlagichi (360° aylanadi)", "car", "photo-1764347923709-fc48487f2486", 129000, 199000, 4.6, 312, False),
    (6, "Smart soat tasmasi (silikon)", "wearables", "photo-1546868871-7041f2a55e12", 149000, 249000, 4.7, 264, False),
    (7, "Himoya oynasi 9H (to'liq ekran)", "protection", "photo-1784986717521-1171550e9208", 59000, 89000, 4.8, 903, False),
    (8, "Powerbank 20 000 mAh (PD 22.5W)", "charging", "photo-1706275399494-fb26bbc5da63", 289000, 399000, 4.9, 415, True),
    (9, "Simsiz quvvatlagich 15W", "charging", "photo-1591290619618-904f6dd935e3", 219000, 299000, 4.6, 198, False),
    (10, "Simsiz naushnik (ANC, 40 soat)", "audio", "photo-1618366712010-f4ae9c647dcb", 599000, 799000, 4.8, 287, True),
    (11, "Aqlli soat Series Pro (AMOLED)", "wearables", "photo-1579586337278-3befd40fd17a", 899000, 1199000, 4.7, 156, False),
    (12, "Silikon g'iloflar (turli ranglar)", "cases", "photo-1535157412991-2ef801c1748b", 179000, 229000, 4.7, 233, False),
]

FIRST = ["Aziz", "Dilnoza", "Jasur", "Malika", "Sardor", "Nilufar", "Bekzod", "Gulnora", "Otabek",
         "Shahnoza", "Rustam", "Madina", "Javohir", "Zarina", "Ulug'bek", "Kamola", "Sherzod", "Feruza",
         "Doniyor", "Sevara", "Akmal", "Nodira", "Bobur", "Lola"]
LAST = ["Karimov", "Rahimova", "Toshmatov", "Yusupova", "Aliyev", "Nazarova", "Ergashev", "Saidova",
        "Qodirov", "Mirzayeva", "Xolmatov", "Abdullayeva"]
STREETS = ["Chilonzor 9-kvartal", "Yunusobod 4-mavze", "Mirzo Ulug'bek tumani", "Sergeli 7",
           "Olmazor, Qorasaroy ko'ch.", "Yakkasaroy, Bobur ko'ch.", "Shayxontohur, Navoiy ko'ch."]
TOPICS = ["Mahsulot haqida savol", "Muddatli to'lov", "Yetkazib berish", "Kafolat va qaytarish"]
MESSAGES = ["iPhone 15 ga mos g'ilof bormi?", "Bugun yetkazib bera olasizmi?",
            "Muddatli to'lov shartlari qanday?", "Powerbank qaysi rangda bor?", "", ""]

STAFF = [
    ("sotuvchi", "Sardor", "Sotuvchi"),
    ("omborchi", "Jamshid", "Omborchi"),
    ("menejer", "Dilshod", "Admin"),
]
DEMO_PASSWORD = "imax-demo-2026"


def rphone(rng):
    return f"+998{rng.choice(['90', '91', '93', '94', '97', '99', '88', '33'])}{rng.randint(1000000, 9999999)}"


class Command(BaseCommand):
    help = "CRM uchun demo ma'lumotlarni yaratadi"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Avval CRM ma'lumotlarini o'chirish")

    @transaction.atomic
    def handle(self, *args, **opts):
        rng = random.Random(42)
        if opts["reset"]:
            Lead.objects.all().delete()
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            Customer.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
        elif Product.objects.exists():
            self.stdout.write(self.style.WARNING("Baza bo'sh emas. Qayta yaratish uchun: seed_demo --reset"))
            return

        setup_roles()
        staff = []
        for username, first, group in STAFF:
            u, created = User.objects.get_or_create(username=username, defaults={"first_name": first})
            if created:
                u.set_password(DEMO_PASSWORD)
                u.save()
            u.groups.set([Group.objects.get(name=group)])
            staff.append(u)

        cats = {slug: Category.objects.create(slug=slug, name=name) for slug, name in CATEGORIES}
        products = []
        for sid, name, cat, img, price, old, rating, reviews, is_new in PRODUCTS:
            products.append(Product.objects.create(
                site_id=sid, name=name, sku=f"IMX-{cat[:3].upper()}-{sid:03d}", category=cats[cat],
                price=price, old_price=old, rating=rating, reviews_count=reviews, is_new=is_new, cost_price=int(price * rng.uniform(.52, .66) / 1000) * 1000,
                stock=rng.randint(25, 90), min_stock=rng.choice([5, 8, 10]), image_url=IMG.format(img)))

        customers = []
        used = set()
        for _ in range(48):
            phone = rphone(rng)
            if phone in used:
                continue
            used.add(phone)
            first = rng.choice(FIRST)
            last = rng.choice(LAST)
            if first[-1] == "a" and not last.endswith("a"):
                last += "a"
            customers.append(Customer.objects.create(
                full_name=f"{first} {last}", phone=phone,
                address=rng.choice(STREETS) if rng.random() < .7 else "",
                source=rng.choices(["store", "site", "telegram", "instagram", "phone"], [4, 3, 2, 2, 1])[0]))

        now = timezone.now()
        seller = staff[0]
        n_orders = 0
        for day in range(60, -1, -1):
            for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 4])):
                created = now - timedelta(days=day, hours=rng.randint(0, 9), minutes=rng.randint(0, 59))
                if created > now:
                    created = now
                if day > 3:
                    status = rng.choices(["done", "cancelled"], [92, 8])[0]
                else:
                    status = rng.choice(["new", "confirmed", "shipping", "done"])
                order = Order.objects.create(
                    customer=rng.choice(customers), status="new", created_by=seller,
                    payment_method=rng.choices(["cash", "card", "click", "payme", "installment"], [4, 3, 3, 2, 1])[0],
                    is_paid=status == "done", discount=rng.choice([0, 0, 0, 10000, 20000]))
                for p in rng.sample(products, rng.choice([1, 1, 2, 2, 3])):
                    OrderItem.objects.create(order=order, product=p, quantity=rng.choice([1, 1, 1, 2, 3]),
                                             price=p.price)
                order.status = status
                order.save(update_fields=["status"])
                order.sync_stock()
                Order.objects.filter(pk=order.pk).update(created_at=created, updated_at=created)
                n_orders += 1

        # Lidlar: bir nechtasi yangi, qolganlari ishlangan
        for i in range(14):
            created = now - timedelta(days=rng.randint(0, 20), hours=rng.randint(0, 12))
            cart = [{"id": p.site_id, "qty": rng.choice([1, 1, 2])} for p in rng.sample(products, rng.choice([0, 1, 2]))]
            lead = Lead.objects.create(
                name=f"{rng.choice(FIRST)}", phone=rphone(rng), topic=rng.choice(TOPICS),
                message=rng.choice(MESSAGES), cart=cart,
                status="new" if i < 5 else rng.choice(["contacted", "converted", "rejected"]),
                assigned_to=None if i < 5 else seller)
            Lead.objects.filter(pk=lead.pk).update(created_at=now - timedelta(hours=i * 3) if i < 5 else created)

        # Kam qolgan mahsulotlar ogohlantirishini ko'rsatish uchun
        for p in rng.sample(products, 3):
            Product.objects.filter(pk=p.pk).update(stock=rng.randint(0, 4))

        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: {len(products)} mahsulot, {len(customers)} mijoz, {n_orders} buyurtma, 14 lid.\n"
            f"Demo xodimlar (parol: {DEMO_PASSWORD}): " + ", ".join(f"{u} ({g})" for u, _, g in STAFF)))
