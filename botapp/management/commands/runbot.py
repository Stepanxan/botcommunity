# /home/user/Work/BotOneCommunity/tgmoderator/botapp/management/commands/runbot.py
import os
import django
from django.core.management.base import BaseCommand
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler
from botapp.handlers import chat_member, messages
from dotenv import load_dotenv

# Ініціалізація Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tgmoderator.settings')
django.setup()

load_dotenv()

BOT_TOKEN = os.getenv("TG_BOT_TOKEN")


class Command(BaseCommand):
    help = "Запускає Telegram-бота"

    def handle(self, *args, **options):
        if not BOT_TOKEN:
            self.stdout.write(
                self.style.ERROR("Не знайдено TG_BOT_TOKEN в .env файлі")
            )
            return

        app = ApplicationBuilder().token(BOT_TOKEN).build()

        # Додаємо обробники команд
        app.add_handler(CommandHandler("start", chat_member.start))

        # Додаємо обробник callback кнопок
        app.add_handler(CallbackQueryHandler(messages.handle_approval))

        self.stdout.write(self.style.SUCCESS("Бот запущено..."))
        self.stdout.write("Натисніть Ctrl+C для зупинки")

        try:
            app.run_polling()
        except KeyboardInterrupt:
            self.stdout.write(self.style.SUCCESS("Бот зупинено"))

    async def debug_callback(update, context):
        print("🔥 CALLBACK UPDATE:", update.to_dict())