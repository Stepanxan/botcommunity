from django.core.management.base import BaseCommand
from django.conf import settings
import asyncio
from telegram import __version__ as tg_version
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ChatMemberHandler

from botapp.handlers.commands import start
from botapp.handlers.callbacks import approval_callback
from botapp.handlers.messages import echo
from botapp.handlers.chat_member import chat_member_update


class Command(BaseCommand):
    help = "Run Telegram bot (long-running)."

    def handle(self, *args, **options):
        token = getattr(settings, "BOT_TOKEN", None)
        if not token:
            self.stderr.write("BOT_TOKEN is not set in settings.")
            return

        app = ApplicationBuilder().token(token).build()

        # Handlers
        app.add_handler(CallbackQueryHandler(approval_callback, pattern=r'^(approve|reject):'))
        app.add_handler(CommandHandler("start", start))
        app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), echo))
        app.add_handler(ChatMemberHandler(chat_member_update, chat_member_types=ChatMemberHandler.CHAT_MEMBER))

        self.stdout.write(f"Starting bot with python-telegram-bot {tg_version}")

        # **Просто викликаємо run_polling без asyncio.run()**
        # Воно саме обробляє event loop
        app.run_polling()

