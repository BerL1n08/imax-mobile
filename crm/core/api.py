"""Do'kon saytidan arizalarni (lidlarni) qabul qiluvchi ochiq API."""
import json

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Lead, Product, normalize_phone
from .notify import notify_new_lead

MAX_BODY = 10_000          # bayt
RATE_LIMIT = 5             # bitta IP dan ...
RATE_WINDOW = 10 * 60      # ... 10 daqiqada


def client_ip(request):
    """Proksi ortida haqiqiy IP: Cloudflare/Render (CF-Connecting-IP), nginx (X-Real-IP),
    yoki X-Forwarded-For dagi oxirgi (proksi o'zi qo'shgan) manzil."""
    if settings.CRM_BEHIND_PROXY:
        for header in ("CF-Connecting-IP", "X-Real-IP"):
            value = request.headers.get(header, "").strip()
            if value:
                return value
        forwarded = [x.strip() for x in request.headers.get("X-Forwarded-For", "").split(",") if x.strip()]
        if forwarded:
            return forwarded[-1]
    return request.META.get("REMOTE_ADDR", "")


def _cors(response, origin):
    if origin and origin in settings.CRM_SITE_ORIGINS:
        response["Access-Control-Allow-Origin"] = origin
        response["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type"
        response["Vary"] = "Origin"
    return response


def _error(msg, origin, status=400):
    return _cors(JsonResponse({"ok": False, "error": msg}, status=status), origin)


def _clean_cart(raw):
    if not isinstance(raw, list):
        return []
    cart = []
    for x in raw[:50]:
        try:
            pid, qty = int(x["id"]), int(x.get("qty", 1))
        except (KeyError, TypeError, ValueError):
            continue
        if pid > 0 and 1 <= qty <= 99:
            cart.append({"id": pid, "qty": qty})
    return cart


@csrf_exempt
def lead_create(request):
    origin = request.headers.get("Origin")
    if origin and origin not in settings.CRM_SITE_ORIGINS:
        return JsonResponse({"ok": False, "error": "Ruxsat berilmagan manba"}, status=403)
    if request.method == "OPTIONS":
        return _cors(HttpResponse(status=204), origin)
    if request.method != "POST":
        return _error("Faqat POST", origin, 405)
    if len(request.body) > MAX_BODY:
        return _error("So'rov juda katta", origin, 413)

    ip = client_ip(request)
    key = f"lead-rate:{ip}"
    hits = cache.get(key, 0)
    if hits >= RATE_LIMIT:
        return _error("Juda ko'p so'rov. Birozdan keyin urinib ko'ring.", origin, 429)
    cache.set(key, hits + 1, RATE_WINDOW)

    try:
        data = json.loads(request.body or b"{}")
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        return _error("Noto'g'ri JSON", origin)

    # Bot-tuzoq: odam ko'rmaydigan maydon to'ldirilgan bo'lsa, jim qabul qilamiz
    if str(data.get("website", "")).strip():
        return _cors(JsonResponse({"ok": True}, status=201), origin)

    name = str(data.get("name", "")).strip()[:150]
    phone = normalize_phone(str(data.get("phone", "")))
    if len(name) < 2:
        return _error("Ismni kiriting", origin)
    if len(phone) != 13 or not phone.startswith("+998"):
        return _error("Telefon raqam noto'g'ri", origin)

    lead = Lead.objects.create(
        name=name,
        phone=phone,
        topic=str(data.get("topic", "")).strip()[:100],
        message=str(data.get("message", "")).strip()[:2000],
        cart=_clean_cart(data.get("cart")),
        source="site",
    )
    notify_new_lead(lead)
    return _cors(JsonResponse({"ok": True, "id": lead.pk}, status=201), origin)


def products(request):
    """Saytdagi katalog: faqat sotuvdagi va saytda ko'rsatiladigan mahsulotlar.

    Ochiq ma'lumot (narx, rasm), shuning uchun har qanday saytdan o'qish mumkin.
    Tannarx va aniq qoldiq berilmaydi — faqat "bor / yo'q".
    """
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        return JsonResponse({"ok": False, "error": "Faqat GET"}, status=405)
    origin = request.headers.get("Origin")
    qs = (Product.objects.filter(is_active=True, show_on_site=True)
          .select_related("category").order_by("-is_new", "name"))
    items = []
    for p in qs:
        img = p.image_src
        if img and img.startswith("/"):
            img = request.build_absolute_uri(img)
        items.append({
            "id": p.site_id,
            "name": p.name,
            "cat": p.category.slug,
            "img": img,
            "price": p.price,
            "old": p.old_price if p.discount_percent else None,
            "rating": float(p.rating),
            "reviews": p.reviews_count,
            "tag": p.site_tag,
            "isNew": p.is_new,
            "inStock": p.stock > 0,
        })
    response = JsonResponse({"ok": True, "products": items})
    response["Access-Control-Allow-Origin"] = "*"
    response["Cache-Control"] = "public, max-age=60"
    return response
