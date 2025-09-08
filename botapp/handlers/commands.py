
import logging
from telegram import Update, ChatMember
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus

from ..services.user_service import UserService
from ..services.moderation_service import ModerationService
from ..services.config_service import ConfigService
from ..utils.formatters import (
    format_user_stats,
    format_chat_stats,
    format_config_info,
    format_moderation_log_entry,
    escape_markdown
)

logger = logging.getLogger(__name__)


class CommandHandler:
    """Обробник команд бота"""

    @staticmethod
    async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /start"""
        user = update.effective_user
        chat = update.effective_chat

        if chat.type == 'private':
            welcome_text = (
                f"👋 Привіт, **{escape_markdown(user.first_name)}**!\n\n"
                f"Я бот для модерації Telegram чатів.\n\n"
                f"**Доступні команди:**\n"
                f"• /help - довідка по командах\n"
                f"• /config - поточна конфігурація\n"
                f"• /stats - статистика\n\n"
                f"Додайте мене до вашого чату як адміністратора для початку роботи!"
            )
        else:
            welcome_text = (
                f"👋 Привіт! Я готовий модерувати цей чат.\n\n"
                f"Використовуйте /help для перегляду доступних команд."
            )

        await update.message.reply_text(
            welcome_text,
            parse_mode='Markdown'
        )

        logger.info(f"Start command executed by {user.id} in chat {chat.id}")

    @staticmethod
    async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /help"""
        user = update.effective_user
        chat = update.effective_chat

        # Перевіряємо чи користувач адміністратор
        is_admin = await CommandHandler._is_user_admin(context, chat.id, user.id)

        if chat.type == 'private' or is_admin:
            help_text = (
                f"🤖 **Довідка по командах бота**\n\n"
                f"**Загальні команди:**\n"
                f"• /start - запуск бота\n"
                f"• /help - ця довідка\n"
                f"• /config - поточна конфігурація\n"
                f"• /stats - статистика чату\n\n"
                f"**Команди модерації (тільки для адмінів):**\n"
                f"• /approve @username - схвалити користувача\n"
                f"• /ban @username [причина] - заблокувати користувача\n"
                f"• /unban @username - розблокувати користувача\n"
                f"• /warn @username [причина] - попередити користувача\n"
                f"• /mute @username [час] - заглушити користувача\n"
                f"• /unmute @username - розглушити користувача\n"
                f"• /logs [кількість] - переглянути логи модерації\n\n"
                f"**Приклади:**\n"
                f"• `/ban @spammer Реклама`\n"
                f"• `/mute @user 60` (заглушити на 60 хвилин)\n"
                f"• `/logs 20` (останні 20 записів)\n"
            )
        else:
            help_text = (
                f"🤖 **Довідка по командах бота**\n\n"
                f"**Доступні команди:**\n"
                f"• /start - запуск бота\n"
                f"• /help - ця довідка\n"
                f"• /stats - статистика чату\n\n"
                f"Команди модерації доступні тільки адміністраторам."
            )

        await update.message.reply_text(
            help_text,
            parse_mode='Markdown'
        )

    @staticmethod
    async def config_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /config"""
        user = update.effective_user
        chat = update.effective_chat

        # Перевіряємо права
        if chat.type != 'private':
            is_admin = await CommandHandler._is_user_admin(context, chat.id, user.id)
            if not is_admin:
                await update.message.reply_text(
                    "❌ Ця команда доступна тільки адміністраторам.",
                    parse_mode='Markdown'
                )
                return

        try:
            config = await ConfigService.get_active_config()

            if not config:
                await update.message.reply_text(
                    "❌ Активна конфігурація не знайдена.",
                    parse_mode='Markdown'
                )
                return

            config_text = format_config_info(config)

            await update.message.reply_text(
                config_text,
                parse_mode='Markdown'
            )

        except Exception as e:
            logger.error(f"Error in config command: {e}")
            await update.message.reply_text(
                "❌ Помилка при отриманні конфігурації.",
                parse_mode='Markdown'
            )

    @staticmethod
    async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /stats"""
        chat = update.effective_chat

        if chat.type == 'private':
            await update.message.reply_text(
                "❌ Ця команда працює тільки в групових чатах.",
                parse_mode='Markdown'
            )
            return

        try:
            # Отримуємо статистику учасників
            chat_stats = await UserService.get_chat_members_count(chat.id)

            # Отримуємо статистику модерації
            moderation_stats = await ModerationService.get_moderation_stats(chat.id)

            stats_text = format_chat_stats(chat_stats)

            if moderation_stats.get('total_actions', 0) > 0:
                stats_text += f"\n\n📋 **Модерація:**"
                stats_text += f"\n🔧 Всього дій: {moderation_stats['total_actions']}"
                stats_text += f"\n📅 За сьогодні: {moderation_stats['today_actions']}"
                stats_text += f"\n📆 За тиждень: {moderation_stats['week_actions']}"

            await update.message.reply_text(
                stats_text,
                parse_mode='Markdown'
            )

        except Exception as e:
            logger.error(f"Error in stats command: {e}")
            await update.message.reply_text(
                "❌ Помилка при отриманні статистики.",
                parse_mode='Markdown'
            )

    @staticmethod
    async def logs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /logs"""
        user = update.effective_user
        chat = update.effective_chat

        # Перевіряємо права
        is_admin = await CommandHandler._is_user_admin(context, chat.id, user.id)
        if not is_admin:
            await update.message.reply_text(
                "❌ Ця команда доступна тільки адміністраторам.",
                parse_mode='Markdown'
            )
            return

        # Отримуємо кількість записів з аргументів команди
        limit = 10
        if context.args:
            try:
                limit = min(int(context.args[0]), 50)  # Максимум 50 записів
            except ValueError:
                await update.message.reply_text(
                    "❌ Невірний формат. Використовуйте: /logs [кількість]",
                    parse_mode='Markdown'
                )
                return

        try:
            logs = await ModerationService.get_chat_logs(chat.id, limit)

            if not logs:
                await update.message.reply_text(
                    "📋 Логи модерації порожні.",
                    parse_mode='Markdown'
                )
                return

            logs_text = f"📋 **Останні {len(logs)} записів логу:**\n\n"

            for log_entry in logs:
                entry_text = format_moderation_log_entry(log_entry)
                logs_text += f"• {entry_text}\n\n"

            # Розбиваємо на частини якщо повідомлення занадто довге
            if len(logs_text) > 4000:
                parts = CommandHandler._split_long_message(logs_text, 4000)
                for part in parts:
                    await update.message.reply_text(part, parse_mode='Markdown')
            else:
                await update.message.reply_text(logs_text, parse_mode='Markdown')

        except Exception as e:
            logger.error(f"Error in logs command: {e}")
            await update.message.reply_text(
                "❌ Помилка при отриманні логів.",
                parse_mode='Markdown'
            )

    @staticmethod
    async def approve_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /approve"""
        await CommandHandler._handle_user_action_command(
            update, context, 'approve', 'схвалити'
        )

    @staticmethod
    async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /ban"""
        await CommandHandler._handle_user_action_command(
            update, context, 'ban', 'заблокувати'
        )

    @staticmethod
    async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /unban"""
        await CommandHandler._handle_user_action_command(
            update, context, 'unban', 'розблокувати'
        )

    @staticmethod
    async def warn_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /warn"""
        await CommandHandler._handle_user_action_command(
            update, context, 'warn', 'попередити'
        )

    @staticmethod
    async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /mute"""
        await CommandHandler._handle_user_action_command(
            update, context, 'mute', 'заглушити'
        )

    @staticmethod
    async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє команду /unmute"""
        await CommandHandler._handle_user_action_command(
            update, context, 'unmute', 'розглушити'
        )

    @staticmethod
    async def _handle_user_action_command(
            update: Update,
            context: ContextTypes.DEFAULT_TYPE,
            action: str,
            action_name: str
    ):
        """Універсальний обробник команд дій над користувачами"""
        user = update.effective_user
        chat = update.effective_chat

        # Перевіряємо права
        is_admin = await CommandHandler._is_user_admin(context, chat.id, user.id)
        if not is_admin:
            await update.message.reply_text(
                "❌ Ця команда доступна тільки адміністраторам.",
                parse_mode='Markdown'
            )
            return

        if not context.args:
            await update.message.reply_text(
                f"❌ Вкажіть користувача. Приклад: /{action} @username",
                parse_mode='Markdown'
            )
            return

        target_username = context.args[0].replace('@', '')
        reason = ' '.join(context.args[1:]) if len(context.args) > 1 else None

        try:
            # Знаходимо користувача
            target_user = await CommandHandler._find_user_by_username(
                context, chat.id, target_username
            )

            if not target_user:
                await update.message.reply_text(
                    f"❌ Користувач @{escape_markdown(target_username)} не знайдений.",
                    parse_mode='Markdown'
                )
                return

            # Виконуємо дію
            success = await CommandHandler._execute_user_action(
                context, action, target_user, chat, user, reason
            )

            if success:
                action_text = f"✅ Користувача @{escape_markdown(target_username)} {action_name}о"
                if reason:
                    action_text += f"\n📝 Причина: {escape_markdown(reason)}"

                await update.message.reply_text(action_text, parse_mode='Markdown')
            else:
                await update.message.reply_text(
                    f"❌ Не вдалося {action_name} користувача.",
                    parse_mode='Markdown'
                )

        except Exception as e:
            logger.error(f"Error in {action} command: {e}")
            await update.message.reply_text(
                f"❌ Помилка при виконанні команди {action}.",
                parse_mode='Markdown'
            )

    @staticmethod
    async def _is_user_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user_id: int) -> bool:
        """Перевіряє чи є користувач адміністратором чату"""
        try:
            member = await context.bot.get_chat_member(chat_id, user_id)
            return member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
        except Exception as e:
            logger.error(f"Error checking admin status: {e}")
            return False

    @staticmethod
    async def _find_user_by_username(context: ContextTypes.DEFAULT_TYPE, chat_id: int, username: str):
        """Знаходить користувача за username"""
        try:
            # Спробуємо знайти в базі даних
            chat_member = await UserService.get_user_in_chat(0, chat_id)  # Треба переробити метод
            # Тут потрібна додаткова логіка для пошуку по username

            return None  # Заглушка, потрібна повноцінна реалізація
        except Exception as e:
            logger.error(f"Error finding user by username: {e}")
            return None

    @staticmethod
    async def _execute_user_action(
            context: ContextTypes.DEFAULT_TYPE,
            action: str,
            target_user,
            chat,
            admin_user,
            reason: str = None
    ) -> bool:
        """Виконує дію над користувачем"""
        try:
            success = False

            if action == 'approve':
                success = await UserService.approve_user(target_user.user_id, chat.id)

            elif action == 'ban':
                await context.bot.ban_chat_member(chat.id, target_user.user_id)
                success = await UserService.ban_user(target_user.user_id, chat.id)

            elif action == 'unban':
                await context.bot.unban_chat_member(chat.id, target_user.user_id)
                success = await UserService.unban_user(target_user.user_id, chat.id)

            elif action == 'warn':
                warning_count = await UserService.increment_warning_count(
                    target_user.user_id, chat.id
                )
                success = warning_count > 0

            elif action == 'mute':
                from telegram import ChatPermissions
                import datetime

                # Отримуємо час заглушення з причини
                mute_minutes = 60  # За замовчуванням 1 година
                if reason and reason.isdigit():
                    mute_minutes = int(reason)
                    reason = None

                until_date = datetime.datetime.now() + datetime.timedelta(minutes=mute_minutes)

                await context.bot.restrict_chat_member(
                    chat.id,
                    target_user.user_id,
                    ChatPermissions(can_send_messages=False),
                    until_date=until_date
                )
                success = await UserService.restrict_user(target_user.user_id, chat.id)

            elif action == 'unmute':
                from telegram import ChatPermissions

                await context.bot.restrict_chat_member(
                    chat.id,
                    target_user.user_id,
                    ChatPermissions(
                        can_send_messages=True,
                        can_send_media_messages=True,
                        can_send_polls=True,
                        can_send_other_messages=True,
                        can_add_web_page_previews=True,
                        can_change_info=False,
                        can_invite_users=False,
                        can_pin_messages=False
                    )
                )
                success = await UserService.unrestrict_user(target_user.user_id, chat.id)

            # Логуємо дію
            if success:
                await ModerationService.log_action(
                    action=action,
                    user_id=target_user.user_id,
                    username=getattr(target_user, 'username', None),
                    first_name=getattr(target_user, 'first_name', None),
                    chat_id=chat.id,
                    chat_title=chat.title,
                    admin_user_id=admin_user.id,
                    admin_username=admin_user.username,
                    reason=reason
                )

            return success

        except Exception as e:
            logger.error(f"Error executing user action {action}: {e}")
            return False

    @staticmethod
    def _split_long_message(text: str, max_length: int = 4000) -> list:
        """Розбиває довге повідомлення на частини"""
        if len(text) <= max_length:
            return [text]

        parts = []
        current_part = ""

        for line in text.split('\n'):
            if len(current_part) + len(line) + 1 > max_length:
                if current_part:
                    parts.append(current_part)
                    current_part = line
                else:
                    # Якщо один рядок занадто довгий, обрізаємо його
                    parts.append(line[:max_length])
            else:
                if current_part:
                    current_part += '\n' + line
                else:
                    current_part = line

        if current_part:
            parts.append(current_part)

        return parts