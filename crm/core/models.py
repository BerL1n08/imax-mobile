"""IMax Mobile CRM — ma'lumotlar bazasi modellari.

Pul summalari butun so'mda saqlanadi (tiyinsiz), shuning uchun PositiveBigIntegerField.
"""
import re

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import F, Max, Sum
from django.urls import reverse


def normalize_phone(raw: str) -> str:
    """Har qanday yozilgan raqamni '+998901234567' ko'rinishiga keltiradi."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:  # 901234567
        digits = "998" + digits
    return "+" + digits if digits else ""


def format_phone(phone: str) -> str:
    """'+998901234567' -> '+998 90 123 45 67'."""
    d = re.sub(r"\D", "", phone or "")
    if len(d) == 12:
        return f"+{d[:3]} {d[3:5]} {d[5:8]} {d[8:10]} {d[10:]}"
    return phone


class Category(models.Model):
    name = models.CharField("Nomi", max_length=100, unique=True)
    slug = models.SlugField("Kod", max_length=50, unique=True,
                            help_text="Saytdagi filtr kodi, masalan: cases, charging")

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField("Nomi", max_length=200)
    sku = models.CharField("Artikul (SKU)", max_length=50, unique=True)
    category = models.ForeignKey(Category, verbose_name="Kategoriya", on_delete=models.PROTECT,
                                 related_name="products")
    site_id = models.PositiveIntegerField("Saytdagi ID", null=True, blank=True, unique=True,
                                          help_text="Do'kon saytidagi mahsulot raqami (savatni bog'lash uchun)")
    price = models.PositiveBigIntegerField("Sotuv narxi (so'm)")
    old_price = models.PositiveBigIntegerField("Eski narx (so'm)", null=True, blank=True,
                                               help_text="To'ldirilsa, saytda ustidan chizilib, chegirma % ko'rsatiladi")
    cost_price = models.PositiveBigIntegerField("Tannarx (so'm)", default=0)
    stock = models.IntegerField("Qoldiq (dona)", default=0)
    min_stock = models.PositiveIntegerField("Minimal qoldiq", default=5,
                                            help_text="Qoldiq shundan kam bo'lsa ogohlantiriladi")
    image = models.ImageField("Rasm (yuklash)", upload_to="products/", blank=True)
    image_url = models.URLField("Rasm havolasi", blank=True,
                                help_text="Rasm yuklanmagan bo'lsa, shu havoladagi rasm ishlatiladi")
    is_new = models.BooleanField("Saytda \"Yangi\" belgisi", default=False)
    rating = models.DecimalField("Saytdagi reyting", max_digits=2, decimal_places=1, default=5,
                                 validators=[MinValueValidator(0), MaxValueValidator(5)])
    reviews_count = models.PositiveIntegerField("Sharhlar soni", default=0)
    show_on_site = models.BooleanField("Saytda ko'rsatish", default=True)
    is_active = models.BooleanField("Sotuvda", default=True)
    created_at = models.DateTimeField("Qo'shilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Saytdagi savat mahsulotni site_id bo'yicha taniydi, shuning uchun u doim bo'lishi kerak
        if self.site_id is None:
            last = Product.objects.aggregate(m=Max("site_id"))["m"] or 0
            self.site_id = last + 1
        super().save(*args, **kwargs)

    @property
    def image_src(self):
        return self.image.url if self.image else self.image_url

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return round((self.old_price - self.price) * 100 / self.old_price)
        return 0

    @property
    def site_tag(self):
        if self.is_new:
            return "Yangi"
        return f"-{self.discount_percent}%" if self.discount_percent else ""

    @property
    def is_low_stock(self):
        return self.stock <= self.min_stock

    @property
    def margin(self):
        return self.price - self.cost_price


class Customer(models.Model):
    SOURCE_CHOICES = [
        ("site", "Sayt"),
        ("store", "Do'kon"),
        ("telegram", "Telegram"),
        ("instagram", "Instagram"),
        ("phone", "Qo'ng'iroq"),
        ("other", "Boshqa"),
    ]

    full_name = models.CharField("F.I.Sh.", max_length=150)
    phone = models.CharField("Telefon", max_length=20, unique=True)
    address = models.CharField("Manzil", max_length=255, blank=True)
    source = models.CharField("Qayerdan keldi", max_length=20, choices=SOURCE_CHOICES, default="store")
    note = models.TextField("Izoh", blank=True)
    created_at = models.DateTimeField("Qo'shilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Mijoz"
        verbose_name_plural = "Mijozlar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} ({self.phone_display})"

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("customer_detail", args=[self.pk])

    @property
    def phone_display(self):
        return format_phone(self.phone)

    @property
    def total_spent(self):
        return sum(o.total for o in self.orders.exclude(status=Order.Status.CANCELLED))


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        CONFIRMED = "confirmed", "Tasdiqlandi"
        SHIPPING = "shipping", "Yetkazilmoqda"
        DONE = "done", "Yakunlandi"
        CANCELLED = "cancelled", "Bekor qilindi"

    class Payment(models.TextChoices):
        CASH = "cash", "Naqd"
        CARD = "card", "Karta (Uzcard/Humo)"
        CLICK = "click", "Click"
        PAYME = "payme", "Payme"
        INSTALLMENT = "installment", "Muddatli to'lov"

    # Ombor qoldig'idan ayiriladigan holatlar
    STOCK_STATUSES = {Status.CONFIRMED, Status.SHIPPING, Status.DONE}

    customer = models.ForeignKey(Customer, verbose_name="Mijoz", on_delete=models.PROTECT,
                                 related_name="orders")
    status = models.CharField("Holati", max_length=20, choices=Status.choices, default=Status.NEW)
    payment_method = models.CharField("To'lov turi", max_length=20, choices=Payment.choices,
                                      default=Payment.CASH)
    is_paid = models.BooleanField("To'langan", default=False)
    discount = models.PositiveBigIntegerField("Chegirma (so'm)", default=0)
    delivery_address = models.CharField("Yetkazish manzili", max_length=255, blank=True)
    note = models.TextField("Izoh", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Kiritgan xodim",
                                   on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="orders_created")
    stock_applied = models.BooleanField(default=False, editable=False,
                                        help_text="Qoldiqdan ayirilganmi (ichki belgi)")
    created_at = models.DateTimeField("Sana", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("Yangilangan", auto_now=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.number} — {self.customer.full_name}"

    def get_absolute_url(self):
        return reverse("order_detail", args=[self.pk])

    @property
    def number(self):
        return f"#{self.pk:05d}" if self.pk else "#—"

    @property
    def subtotal(self):
        return sum(i.line_total for i in self.items.all())

    @property
    def total(self):
        return max(self.subtotal - self.discount, 0)

    @property
    def profit(self):
        return sum((i.price - i.cost_price) * i.quantity for i in self.items.all()) - self.discount

    @transaction.atomic
    def sync_stock(self):
        """Holatga qarab ombor qoldig'ini ayiradi yoki qaytaradi. Takroriy chaqirish xavfsiz."""
        should_apply = self.status in self.STOCK_STATUSES
        if should_apply == self.stock_applied:
            return
        sign = -1 if should_apply else 1
        for item in self.items.select_related("product"):
            Product.objects.filter(pk=item.product_id).update(stock=F("stock") + sign * item.quantity)
        self.stock_applied = should_apply
        Order.objects.filter(pk=self.pk).update(stock_applied=should_apply)

    @transaction.atomic
    def release_stock(self):
        """Tahrirlashdan oldin: avval ayirilgan qoldiqni omborga qaytaradi."""
        if self.stock_applied:
            for item in self.items.all():
                Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
            self.stock_applied = False
            Order.objects.filter(pk=self.pk).update(stock_applied=False)

    def set_status(self, status):
        self.status = status
        self.save(update_fields=["status", "updated_at"])
        self.sync_stock()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, verbose_name="Mahsulot", on_delete=models.PROTECT,
                                related_name="order_items")
    quantity = models.PositiveIntegerField("Soni", default=1)
    price = models.PositiveBigIntegerField("Narxi (so'm)", help_text="Sotuv paytidagi narx")
    cost_price = models.PositiveBigIntegerField("Tannarx", default=0, editable=False)

    class Meta:
        verbose_name = "Buyurtma qatori"
        verbose_name_plural = "Buyurtma qatorlari"

    def __str__(self):
        return f"{self.product} × {self.quantity}"

    def save(self, *args, **kwargs):
        if not self.cost_price and self.product_id:
            self.cost_price = self.product.cost_price
        super().save(*args, **kwargs)

    @property
    def line_total(self):
        return self.price * self.quantity


class Lead(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        CONTACTED = "contacted", "Bog'lanildi"
        CONVERTED = "converted", "Buyurtmaga aylandi"
        REJECTED = "rejected", "Rad etildi"

    name = models.CharField("Ismi", max_length=150)
    phone = models.CharField("Telefon", max_length=20)
    topic = models.CharField("Mavzu", max_length=100, blank=True)
    message = models.TextField("Xabar", blank=True)
    cart = models.JSONField("Savat", default=list, blank=True,
                            help_text="Saytdan kelgan savat: [{id, qty}]")
    source = models.CharField("Manba", max_length=20, default="site")
    status = models.CharField("Holati", max_length=20, choices=Status.choices, default=Status.NEW)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Mas'ul xodim",
                                    on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="leads")
    customer = models.ForeignKey(Customer, verbose_name="Mijoz", on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name="leads")
    order = models.OneToOneField(Order, verbose_name="Buyurtma", on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name="lead")
    comment = models.TextField("Xodim izohi", blank=True)
    created_at = models.DateTimeField("Kelgan vaqti", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Lid (ariza)"
        verbose_name_plural = "Lidlar (arizalar)"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.phone_display}"

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("lead_detail", args=[self.pk])

    @property
    def phone_display(self):
        return format_phone(self.phone)

    def cart_lines(self):
        """Savatdagi saytdagi ID larni CRM mahsulotlariga bog'laydi."""
        ids = [int(x.get("id", 0)) for x in self.cart if isinstance(x, dict)]
        products = {p.site_id: p for p in Product.objects.filter(site_id__in=ids)}
        lines = []
        for x in self.cart:
            if not isinstance(x, dict):
                continue
            p = products.get(int(x.get("id", 0)))
            qty = max(int(x.get("qty", 1)), 1)
            lines.append({"product": p, "site_id": x.get("id"), "qty": qty,
                          "total": p.price * qty if p else 0})
        return lines

    @property
    def cart_total(self):
        return sum(line["total"] for line in self.cart_lines())


def revenue_between(start, end):
    """Berilgan oraliqdagi (bekor qilinmagan) buyurtmalar tushumi."""
    qs = OrderItem.objects.filter(order__created_at__gte=start, order__created_at__lt=end).exclude(
        order__status=Order.Status.CANCELLED)
    gross = qs.aggregate(s=Sum(F("price") * F("quantity")))["s"] or 0
    disc = Order.objects.filter(created_at__gte=start, created_at__lt=end).exclude(
        status=Order.Status.CANCELLED).aggregate(s=Sum("discount"))["s"] or 0
    return gross - disc
