from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.notify import send_telegram


class Command(BaseCommand):
    help = "Telegram sozlamalarini tekshirish uchun sinov xabarini yuboradi"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
            raise CommandError("TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID o'rnatilmagan (.env faylini tekshiring)")
        if send_telegram("✅ IMax CRM: Telegram xabarnomasi ishlayapti"):
            self.stdout.write(self.style.SUCCESS("Xabar yuborildi — guruhni tekshiring"))
        else:
            raise CommandError("Yuborilmadi: token, chat ID yoki bot guruhga qo'shilganini tekshiring")
