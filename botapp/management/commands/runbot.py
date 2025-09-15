from django.core.management.base import BaseCommand
from django.conf import settings
import asyncio
from telegram import __version__ as tg_version
from botapp.bot import application

class Command(BaseCommand):
    help = "Run Telegram bot with webhook support."

    def add_arguments(self, parser):
        parser.add_argument('--webhook-url', type=str, help='Webhook URL для встановлення')
        parser.add_argument('--polling', action='store_true', help='Використовувати polling замість webhook')

    def handle(self, *args, **options):
        token = getattr(settings, "BOT_TOKEN", None)
        if not token:
            self.stderr.write("BOT_TOKEN is not set in settings.")
            return

        self.stdout.write(f"Starting bot with python-telegram-bot {tg_version}")

        if options.get('polling'):
            # Режим polling
            self.stdout.write("Using polling mode")
            application.run_polling()
        else:
            # Режим webhook
            webhook_url = options.get('webhook_url')
            if webhook_url:
                asyncio.run(self.setup_webhook(webhook_url))
            else:
                self.stdout.write("Webhook mode selected but no URL provided. Use --webhook-url parameter")

    async def setup_webhook(self, webhook_url):
        """Встановлення webhook"""
        try:
            await application.bot.set_webhook(url=webhook_url)
            self.stdout.write(f"Webhook set to: {webhook_url}")
        except Exception as e:
            self.stderr.write(f"Failed to set webhook: {e}")