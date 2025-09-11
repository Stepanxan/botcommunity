import os
from django.core.management.base import BaseCommand
from botapp.models import BotConfig
from dotenv import load_dotenv

load_dotenv()


class Command(BaseCommand):
    help = "Ініціалізує конфігурацію бота з environment variables"

    def handle(self, *args, **options):
        admin_chat_id = os.getenv("TG_ADMIN_CHAT_ID")
        user_chat_id = os.getenv("TG_USER_CHAT_ID")

        if not admin_chat_id or not user_chat_id:
            self.stdout.write(
                self.style.ERROR("Не знайдено TG_ADMIN_CHAT_ID або TG_USER_CHAT_ID в .env файлі")
            )
            return

        # Створюємо або оновлюємо конфігурацію
        config, created = BotConfig.objects.get_or_create(
            name="Main config",
            defaults={
                'admin_chat_id': int(admin_chat_id),
                'user_chat_id': int(user_chat_id),
                'is_active': True,
                'welcome_enabled': True,
                'require_approval': True,
            }
        )

        if not created:
            config.admin_chat_id = int(admin_chat_id)
            config.user_chat_id = int(user_chat_id)
            config.is_active = True
            config.save()

        action = "створено" if created else "оновлено"

        self.stdout.write(
            self.style.SUCCESS(f"Конфігурацію {action} успішно!")
        )
        self.stdout.write(f"Admin Chat ID: {admin_chat_id}")
        self.stdout.write(f"User Chat ID: {user_chat_id}")