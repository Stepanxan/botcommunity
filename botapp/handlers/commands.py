from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from ..services.user_service import get_or_create_user_from_telegram
from ..services.config_service import get_admin_chat_id
import logging

logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tg_user = update.effective_user
    logger.info(f"Start command from user: {tg_user.id} @{tg_user.username}")

    # створюємо/отримуємо користувача в БД
    user_obj, created = await get_or_create_user_from_telegram(tg_user)

    # відповідаємо користувачу
    await update.effective_message.reply_text(
        f"Привіт, {tg_user.first_name}! Дякуємо, твій запит на приєднання надіслано адміністратору."
    )

    # надсилаємо кнопки адміну в групі
    admin_chat_id = get_admin_chat_id()  # це id групи, де є адміністратор
    logger.info(f"Sending approve/reject to admin chat: {admin_chat_id}")

    keyboard = [[
        InlineKeyboardButton("✅ Схвалити", callback_data=f"approve:{tg_user.id}"),
        InlineKeyboardButton("❌ Відхилити", callback_data=f"reject:{tg_user.id}")
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = (
        f"Користувач хоче приєднатись:\n"
        f"- id: {tg_user.id}\n"
        f"- username: @{tg_user.username or ''}\n"
        f"- name: {tg_user.first_name} {tg_user.last_name or ''}\n\n"
        "Натисніть кнопку, щоб прийняти або відхилити."
    )

    await context.bot.send_message(
        chat_id=admin_chat_id,
        text=text,
        reply_markup=reply_markup
    )