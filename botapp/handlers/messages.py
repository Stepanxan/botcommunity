from telegram import Update
from telegram.ext import ContextTypes

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # приклад: відповідаємо на будь-яке текстове повідомлення (опціонально)
    text = update.effective_message.text
    if text and text.startswith("/"):
        return
    await update.effective_message.reply_text("Я бот-модератор. Напиши /start щоб зареєструватися.")
