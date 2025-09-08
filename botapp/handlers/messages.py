# /home/user/Work/BotOneCommunity/tgmoderator/botapp/handlers/messages.py
import logging
from telegram import Update
from telegram.ext import ContextTypes

from ..services.user_service import UserService
from ..services.moderation_service import ModerationService
from ..services.config_service import ConfigService

logger = logging.getLogger(__name__)


class MessageHandler:
    """Обробник повідомлень"""

    @staticmethod
    async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє текстові повідомлення"""
        message = update.message
        user = update.effective_user
        chat = update.effective_chat

        if not message or not message.text:
            return

        try:
            # Оновлюємо лічильник повідомлень користувача
            await UserService.increment_message_count(user.id, chat.id)

            # Тут можна додати перевірку на заборонені слова, спам тощо
            # await MessageHandler._check_for_violations(message, user, chat, context)

        except Exception as e:
            logger.error(f"Error handling text message: {e}")

    @staticmethod
    async def handle_media_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє медіа повідомлення"""
        message = update.message
        user = update.effective_user
        chat = update.effective_chat

        try:
            # Оновлюємо лічильник повідомлень користувача
            await UserService.increment_message_count(user.id, chat.id)

            # Тут можна додати специфічну логіку для медіа
            # наприклад, обмеження на розмір файлів, типи медіа тощо

        except Exception as e:
            logger.error(f"Error handling media message: {e}")

    @staticmethod
    async def handle_sticker_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє повідомлення зі стікерами"""
        message = update.message
        user = update.effective_user
        chat = update.effective_chat

        try:
            # Оновлюємо лічильник повідомлень користувача
            await UserService.increment_message_count(user.id, chat.id)

        except Exception as e:
            logger.error(f"Error handling sticker message: {e}")

    @staticmethod
    async def _check_for_violations(message, user, chat, context):
        """Перевіряє повідомлення на порушення (заготовка для майбутнього розширення)"""
        # Тут буде логіка перевірки:
        # - заборонених слів
        # - спаму
        # - посилань
        # - тощо
        pass