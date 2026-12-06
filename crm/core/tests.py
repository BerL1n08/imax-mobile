import json

from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Customer, Lead, Order, OrderItem, Product
from .roles import setup_roles

SITE = "http://localhost:5500"


@override_settings(CRM_SITE_ORIGINS=[SITE])
class BaseCase(TestCase):
    def setUp(self):
        cache.clear()
        setup_roles()
        cat = Category.objects.create(name="G'iloflar", slug="cases")
        self.p1 = Product.objects.create(name="G'ilof", sku="A1", category=cat, price=100_000,
                                         cost_price=60_000, stock=10, site_id=1)
        self.p2 = Product.objects.create(name="Kabel", sku="A2", category=cat, price=50_000,
                                         cost_price=20_000, stock=5, site_id=2)
        self.customer = Customer.objects.create(full_name="Aziz Karimov", phone="+998 90 123 45 67")

    def user(self, group):
        u = User.objects.create_user(group.lower(), password="x-pass-12345")
        u.groups.add(Group.objects.get(name=group))
        self.client.force_login(u)
        return u

    def make_order(self, status="new"):
        o = Order.objects.create(customer=self.customer, discount=10_000)
        OrderItem.objects.create(order=o, product=self.p1, quantity=2, price=100_000)
        OrderItem.objects.create(order=o, product=self.p2, quantity=1, price=50_000)
        o.set_status(status)
        return o


class ModelTests(BaseCase):
    def test_phone_is_normalized(self):
        self.assertEqual(self.customer.phone, "+998901234567")
        self.assertEqual(self.customer.phone_display, "+998 90 123 45 67")

    def test_totals_and_profit(self):
        o = self.make_order()
        self.assertEqual(o.subtotal, 250_000)
        self.assertEqual(o.total, 240_000)
        self.assertEqual(o.profit, (40_000 * 2 + 30_000) - 10_000)

    def test_stock_moves_with_status(self):
        o = self.make_order()
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 10)  # yangi buyurtma ombordan ayirmaydi
        o.set_status(Order.Status.CONFIRMED)
        o.set_status(Order.Status.DONE)      # ikki marta ayirmasligi kerak
        self.p1.refresh_from_db(); self.p2.refresh_from_db()
        self.assertEqual((self.p1.stock, self.p2.stock), (8, 4))
        o.set_status(Order.Status.CANCELLED)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 10)


class ApiTests(BaseCase):
    url = "/api/leads/"

    def post(self, data, origin=SITE):
        return self.client.post(self.url, json.dumps(data), content_type="application/json",
                                HTTP_ORIGIN=origin)

    def test_creates_lead_with_cart(self):
        r = self.post({"name": "Malika", "phone": "+998 91 111 22 33", "topic": "Savol",
                       "cart": [{"id": 1, "qty": 2}, {"id": "x"}, {"id": 2, "qty": 500}]})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r["Access-Control-Allow-Origin"], SITE)
        lead = Lead.objects.get()
        self.assertEqual(lead.phone, "+998911112233")
        self.assertEqual(lead.cart, [{"id": 1, "qty": 2}])  # noto'g'ri qatorlar tashlanadi
        self.assertEqual(lead.cart_total, 200_000)

    def test_rejects_bad_input_and_foreign_origin(self):
        self.assertEqual(self.post({"name": "A", "phone": "+998911112233"}).status_code, 400)
        self.assertEqual(self.post({"name": "Ali", "phone": "123"}).status_code, 400)
        self.assertEqual(self.post({"name": "Ali", "phone": "+998911112233"},
                                   origin="https://evil.example").status_code, 403)
        self.assertFalse(Lead.objects.exists())

    def test_honeypot_and_rate_limit(self):
        r = self.post({"name": "Bot", "phone": "+998911112233", "website": "spam"})
        self.assertEqual(r.status_code, 201)
        self.assertFalse(Lead.objects.exists())
        for _ in range(4):
            self.post({"name": "Ali", "phone": "+998911112233"})
        self.assertEqual(self.post({"name": "Ali", "phone": "+998911112233"}).status_code, 429)

    def test_preflight(self):
        r = self.client.options(self.url, HTTP_ORIGIN=SITE)
        self.assertEqual(r.status_code, 204)
        self.assertIn("POST", r["Access-Control-Allow-Methods"])


class ViewTests(BaseCase):
    def test_login_required(self):
        r = self.client.get("/")
        self.assertRedirects(r, "/login/?next=/")

    def test_all_pages_render_for_admin_role(self):
        self.user("Admin")
        o = self.make_order()
        lead = Lead.objects.create(name="Ali", phone="+998911112233", cart=[{"id": 1, "qty": 1}])
        for url in ["/", "/leads/", f"/leads/{lead.pk}/", "/customers/", f"/customers/{self.customer.pk}/",
                    "/customers/new/", "/products/", "/products/new/", f"/products/{self.p1.pk}/edit/",
                    "/orders/", "/orders/new/", f"/orders/{o.pk}/", f"/orders/{o.pk}/edit/",
                    "/orders/?q=Aziz&status=new", "/products/?low=1"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_storekeeper_cannot_see_customers(self):
        self.user("Omborchi")
        self.assertEqual(self.client.get("/customers/").status_code, 403)
        self.assertEqual(self.client.get("/products/").status_code, 200)

    def test_lead_convert_creates_customer_and_order(self):
        self.user("Sotuvchi")
        lead = Lead.objects.create(name="Yangi", phone="+998935554433", cart=[{"id": 1, "qty": 3}])
        r = self.client.post(reverse("lead_convert", args=[lead.pk]))
        lead.refresh_from_db()
        self.assertEqual(lead.status, Lead.Status.CONVERTED)
        self.assertRedirects(r, lead.order.get_absolute_url())
        self.assertEqual(lead.order.customer.phone, "+998935554433")
        self.assertEqual(lead.order.total, 300_000)

    def test_create_and_edit_order_keeps_stock_right(self):
        self.user("Sotuvchi")
        data = {
            "customer": self.customer.pk, "status": "confirmed", "payment_method": "cash",
            "discount": 0, "delivery_address": "", "note": "",
            "items-TOTAL_FORMS": 1, "items-INITIAL_FORMS": 0, "items-MIN_NUM_FORMS": 1,
            "items-MAX_NUM_FORMS": 1000,
            "items-0-product": self.p1.pk, "items-0-quantity": 3, "items-0-price": "",
        }
        r = self.client.post("/orders/new/", data)
        order = Order.objects.get()
        self.assertRedirects(r, order.get_absolute_url())
        self.assertEqual(order.items.get().price, 100_000)  # narx avtomatik qo'yildi
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 7)

        item = order.items.get()
        data.update({"items-INITIAL_FORMS": 1, "items-0-id": item.pk, "items-0-order": order.pk,
                     "items-0-quantity": 1, "items-0-price": 100_000})
        self.client.post(f"/orders/{order.pk}/edit/", data)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 9)


class ProductsApiTests(BaseCase):
    def test_lists_only_site_products_without_secrets(self):
        self.p1.old_price = 150_000
        self.p1.save()
        Product.objects.filter(pk=self.p2.pk).update(stock=0)
        Product.objects.create(name="Yashirin", sku="A3", category=self.p1.category, price=1,
                               show_on_site=False)
        r = self.client.get("/api/products/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Access-Control-Allow-Origin"], "*")
        items = {p["name"]: p for p in r.json()["products"]}
        self.assertEqual(set(items), {"G'ilof", "Kabel"})
        g = items["G'ilof"]
        self.assertEqual((g["id"], g["cat"], g["price"], g["old"], g["tag"], g["inStock"]),
                         (1, "cases", 100_000, 150_000, "-33%", True))
        self.assertFalse(items["Kabel"]["inStock"])
        self.assertNotIn("cost_price", g)
        self.assertNotIn("stock", g)

    def test_new_product_gets_site_id(self):
        p = Product.objects.create(name="Yangi", sku="A9", category=self.p1.category, price=5)
        self.assertEqual(p.site_id, 3)


@override_settings(CRM_SITE_ORIGINS=[SITE], TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="-1",
                   CRM_BASE_URL="https://crm.test")
class TelegramTests(BaseCase):
    def test_message_contains_lead_and_cart(self):
        from .notify import lead_message
        lead = Lead.objects.create(name="Ali <b>", phone="+998911112233", topic="Buyurtma",
                                   cart=[{"id": 1, "qty": 2}])
        text = lead_message(lead)
        self.assertIn("Ali &lt;b&gt;", text)  # HTML xavfsiz
        self.assertIn("+998 91 111 22 33", text)
        self.assertIn("G'ilof × 2", text)
        self.assertIn("200 000 so'm", text)
        self.assertIn(f"https://crm.test/leads/{lead.pk}/", text)

    def test_api_sends_notification_after_commit(self):
        from unittest import mock
        with mock.patch("core.notify.send_telegram") as send, \
                self.captureOnCommitCallbacks(execute=True):
            r = self.client.post("/api/leads/", json.dumps({"name": "Ali", "phone": "+998911112233"}),
                                 content_type="application/json", HTTP_ORIGIN=SITE)
            self.assertEqual(r.status_code, 201)
        import time
        for _ in range(50):
            if send.called:
                break
            time.sleep(0.02)
        send.assert_called_once()
        self.assertIn("Ali", send.call_args.args[0])


class ProxyIpTests(BaseCase):
    @override_settings(CRM_BEHIND_PROXY=True)
    def test_rate_limit_uses_real_ip_behind_proxy(self):
        def post(ip):
            return self.client.post("/api/leads/", json.dumps({"name": "Ali", "phone": "+998911112233"}),
                                    content_type="application/json", HTTP_ORIGIN=SITE, HTTP_X_REAL_IP=ip)
        for _ in range(5):
            self.assertEqual(post("1.1.1.1").status_code, 201)
        self.assertEqual(post("1.1.1.1").status_code, 429)
        self.assertEqual(post("2.2.2.2").status_code, 201)  # boshqa mijoz bloklanmaydi


class DeployCommandsTests(TestCase):
    def test_seed_catalog_is_idempotent(self):
        from django.core.management import call_command
        call_command("seed_catalog", verbosity=0)
        call_command("seed_catalog", verbosity=0)
        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(Product.objects.get(site_id=8).cost_price, 0)

    def test_ensure_admin_uses_env_once(self):
        import os
        from unittest import mock
        from django.core.management import call_command
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_USERNAME": "boss",
                                          "DJANGO_SUPERUSER_PASSWORD": "x-Very-Long-pass-1"}):
            call_command("ensure_admin", verbosity=0)
            call_command("ensure_admin", verbosity=0)
        self.assertEqual(User.objects.filter(is_superuser=True).count(), 1)
        self.assertTrue(User.objects.get(username="boss").check_password("x-Very-Long-pass-1"))

    @override_settings(CRM_BEHIND_PROXY=True)
    def test_client_ip_prefers_cloudflare_header(self):
        from django.test import RequestFactory
        from .api import client_ip
        rf = RequestFactory()
        self.assertEqual(client_ip(rf.get("/", HTTP_CF_CONNECTING_IP="5.5.5.5",
                                          HTTP_X_FORWARDED_FOR="1.1.1.1, 9.9.9.9")), "5.5.5.5")
        self.assertEqual(client_ip(rf.get("/", HTTP_X_FORWARDED_FOR="1.1.1.1, 9.9.9.9")), "9.9.9.9")
