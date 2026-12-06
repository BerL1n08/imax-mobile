from django.core.management.base import BaseCommand

from core.roles import setup_roles


class Command(BaseCommand):
    help = "Admin, Sotuvchi, Omborchi rollarini (guruhlarini) yaratadi yoki yangilaydi"

    def handle(self, *args, **options):
        names = setup_roles()
        self.stdout.write(self.style.SUCCESS("Rollar tayyor: " + ", ".join(names)))
