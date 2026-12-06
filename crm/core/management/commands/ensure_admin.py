"""Bosh admin hali yo'q bo'lsa, DJANGO_SUPERUSER_USERNAME va DJANGO_SUPERUSER_PASSWORD
muhit o'zgaruvchilaridan yaratadi. Terminalsiz hostinglar (Render bepul tarifi) uchun."""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Superuser yo'q bo'lsa, muhit o'zgaruvchilaridan yaratadi"

    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write("Admin bor — o'tkazib yuborildi")
            return
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not username or not password:
            self.stdout.write(self.style.WARNING(
                "DJANGO_SUPERUSER_USERNAME / DJANGO_SUPERUSER_PASSWORD o'rnatilmagan — admin yaratilmadi"))
            return
        User.objects.create_superuser(username=username, password=password,
                                      email=os.environ.get("DJANGO_SUPERUSER_EMAIL", ""))
        self.stdout.write(self.style.SUCCESS(f"Admin '{username}' yaratildi"))
