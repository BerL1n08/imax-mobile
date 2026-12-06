"""Yangi lid (ariza) kelganda Telegram guruhiga xabar yuborish.

Sozlash (muhit o'zgaruvchilari):
  TELEGRAM_BOT_TOKEN  — @BotFather bergan token
  TELEGRAM_CHAT_ID    — sotuvchilar guruhi ID si (masalan -1001234567890)
  CRM_BASE_URL        — xabardagi havola uchun, masalan https://crm.imaxmobile.uz
Token yoki chat ID bo'lmasa, hech narsa yuborilmaydi.
"""
import json
import logging
import threading
import urllib.request
from html import escape

from django.conf import settings
from django.db import transaction

from .templatetags.crm import som

log = logging.getLogger(__name__)


def _t(value):
    """Matn uchun: faqat <, >, & ni almashtiradi (apostrof o'zbekchada ko'p uchraydi)."""
    return escape(str(value), quote=False)


def lead_message(lead):
    lines = [
        "🆕 <b>Yangi ariza</b>",
        f"👤 {_t(lead.name)}",
        f"📞 {_t(lead.phone_display)}",
    ]
    if lead.topic:
        lines.append(f"📌 {_t(lead.topic)}")
    if lead.message:
        lines.append(f"💬 {_t(lead.message[:500])}")
    cart = lead.cart_lines()
    if cart:
        lines.append("")
        lines.append("🛒 <b>Savat:</b>")
        for ln in cart:
            name = ln["product"].name if ln["product"] else f"#{ln['site_id']}"
            lines.append(f"• {_t(name)} × {ln['qty']}")
        lines.append(f"<b>Jami: {som(lead.cart_total)}</b>")
    base = getattr(settings, "CRM_BASE_URL", "").rstrip("/")
    if base:
        lines.append("")
        lines.append(f'<a href="{escape(base + lead.get_absolute_url())}">CRMda ochish →</a>')
    return "\n".join(lines)


def send_telegram(text):
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return False
    body = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                       "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status == 200
    except Exception:  # xabar ketmasa ham ariza saqlanib qoladi
        log.exception("Telegramga xabar yuborilmadi")
        return False


def notify_new_lead(lead):
    """Ariza bazaga yozilgandan keyin, so'rovni kutdirmasdan fonda yuboradi."""
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        return
    text = lead_message(lead)
    transaction.on_commit(lambda: threading.Thread(target=send_telegram, args=(text,), daemon=True).start())
