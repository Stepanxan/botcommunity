from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from django.conf import settings
from .handlers.commands import start
from .handlers.callbacks import approval_callback
from .handlers.messages import echo

# Створюємо application один раз
application = ApplicationBuilder().token(settings.BOT_TOKEN).build()

application.add_handler(CallbackQueryHandler(approval_callback, pattern=r'^(approve|reject):'))
application.add_handler(CommandHandler("start", start))
application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), echo))