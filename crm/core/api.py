"""Do'kon saytidan arizalarni (lidlarni) qabul qiluvchi ochiq API."""
import json

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Lead, normalize_phone

MAX_BODY = 10_000          # bayt
RATE_LIMIT = 5             # bitta IP dan ...
RATE_WINDOW = 10 * 60      # ... 10 daqiqada


def _cors(response, origin):
    if origin and origin in settings.CRM_SITE_ORIGINS:
        response["Access-Control-Allow-Origin"] = origin
        response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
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

    ip = request.META.get("REMOTE_ADDR", "")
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
    return _cors(JsonResponse({"ok": True, "id": lead.pk}, status=201), origin)
