"""Bo'sh bazaga saytdagi 12 mahsulot katalogini yuklaydi (mijoz/buyurtma yaratmaydi).

Har ishga tushganda chaqirilsa ham xavfsiz: mahsulot bor bo'lsa hech narsa qilmaydi.
Tannarx 0 va qoldiq 20 dona bo'lib yoziladi — haqiqiy qiymatlarni CRM'da kiriting.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from core.management.commands.seed_demo import CATEGORIES, IMG, PRODUCTS
from core.models import Category, Product


class Command(BaseCommand):
    help = "Bo'sh bazaga boshlang'ich mahsulotlar katalogini yuklaydi"

    @transaction.atomic
    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("Katalog allaqachon bor — o'tkazib yuborildi")
            return
        cats = {}
        for slug, name in CATEGORIES:
            cats[slug], _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})
        for sid, name, cat, img, price, old, rating, reviews, is_new in PRODUCTS:
            Product.objects.create(
                site_id=sid, name=name, sku=f"IMX-{cat[:3].upper()}-{sid:03d}", category=cats[cat],
                price=price, old_price=old, rating=rating, reviews_count=reviews, is_new=is_new,
                cost_price=0, stock=20, min_stock=5, image_url=IMG.format(img))
        self.stdout.write(self.style.SUCCESS(f"{len(PRODUCTS)} ta mahsulot yuklandi"))
