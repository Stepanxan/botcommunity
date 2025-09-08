# /home/user/Work/BotOneCommunity/tgmoderator/botapp/management/commands/runbot.py
import os
import logging
import asyncio
from dotenv import load_dotenv

from django.core.management.base import BaseCommand
from django.conf import settings

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ChatMemberHandler as TelegramChatMemberHandler,
    filters,
    ContextTypes,
)

from ...handlers.chat_member import ChatMemberHandler
from ...handlers.commands import CommandHandler as BotCommandHandler
from ...handlers.messages import MessageHandler as BotMessageHandler

# Завантажуємо .env
load_dotenv()

# Логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Запускає Telegram бота для модерації чату'

    def add_arguments(self, parser):
        parser.add_argument(
            '--token',
            type=str,
            help='Telegram Bot Token (можна встановити через TG_BOT_TOKEN)'
        )
        parser.add_argument(
            '--debug',
            action='store_true',
            help='Увімкнути debug режим'
        )

    def handle(self, *args, **options):
        token = (
                options.get('token')
                or os.getenv('TG_BOT_TOKEN')
                or getattr(settings, 'BOT_TOKEN', None)
        )

        if not token:
            self.stdout.write(self.style.ERROR(
                'Помилка: не вказано токен бота. Використовуйте --token або TG_BOT_TOKEN'
            ))
            return

        self.stdout.write(self.style.SUCCESS('Запускаю Telegram бота...'))

        # Запуск бота без asyncio.run()
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.run_bot(token))
            loop.run_forever()  # бот буде працювати нескінченно
        except RuntimeError:
            # Якщо loop не запущений
            asyncio.run(self.run_bot(token))

    async def run_bot(self, token: str):
        application = Application.builder().token(token).build()
        await self.setup_handlers(application)

        bot_info = await application.bot.get_me()
        logger.info(f"Бот запущено: @{bot_info.username} ({bot_info.first_name})")

        # ✅ запуск polling без закриття loop
        await application.initialize()
        await application.start()
        await application.updater.start_polling()
        await asyncio.Event().wait()  # нескінченне очікування


    async def setup_handlers(self, application):
        """Налаштовує всі обробники подій"""

        # Команди
        for cmd, handler in [
            ("start", BotCommandHandler.start_command),
            ("help", BotCommandHandler.help_command),
            ("config", BotCommandHandler.config_command),
            ("stats", BotCommandHandler.stats_command),
            ("logs", BotCommandHandler.logs_command),
            ("approve", BotCommandHandler.approve_command),
            ("ban", BotCommandHandler.ban_command),
            ("unban", BotCommandHandler.unban_command),
            ("warn", BotCommandHandler.warn_command),
            ("mute", BotCommandHandler.mute_command),
            ("unmute", BotCommandHandler.unmute_command),
        ]:
            application.add_handler(CommandHandler(cmd, handler))

        # Зміни учасників чату
        application.add_handler(
            TelegramChatMemberHandler(
                ChatMemberHandler.handle_chat_member_update,
                TelegramChatMemberHandler.CHAT_MEMBER
            )
        )

        # Callback кнопки
        application.add_handler(
            CallbackQueryHandler(
                ChatMemberHandler.handle_approval_callback,
                pattern=r"^(approve|reject)_\d+_-?\d+$"
            )
        )

        # Текстові повідомлення
        application.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                BotMessageHandler.handle_text_message
            )
        )

        # Медіа повідомлення
        application.add_handler(
            MessageHandler(
                (filters.PHOTO | filters.VIDEO | filters.AUDIO |
                 filters.Document.ALL | filters.VOICE | filters.VIDEO_NOTE),
                BotMessageHandler.handle_media_message
            )
        )

        # Стікери
        application.add_handler(
            MessageHandler(
                filters.Sticker.ALL,
                BotMessageHandler.handle_sticker_message
            )
        )

        # Обробник помилок
        application.add_error_handler(self.error_handler)

        logger.info("Всі обробники налаштовано успішно")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Обробник помилок"""
        logger.error(f"Помилка при обробці оновлення: {context.error}", exc_info=context.error)

        if isinstance(update, Update):
            try:
                if update.effective_chat and update.effective_user:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ Виникла помилка при обробці запиту. Спробуйте ще раз."
                    )
            except Exception as e:
                logger.error(f"Не вдалося відправити повідомлення про помилку: {e}")
