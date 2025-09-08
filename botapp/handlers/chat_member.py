# /home/user/Work/BotOneCommunity/tgmoderator/botapp/handlers/chat_member.py
import asyncio
import logging
from telegram import Update, ChatMember
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus

from ..services.user_service import UserService
from ..services.moderation_service import ModerationService
from ..services.config_service import ConfigService
from ..utils.formatters import format_welcome_message

logger = logging.getLogger(__name__)


class ChatMemberHandler:
    """Обробник подій пов'язаних з учасниками чату"""

    @staticmethod
    async def handle_chat_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє зміни статусу учасників чату"""
        if not update.chat_member:
            return

        chat_member_update = update.chat_member
        chat = chat_member_update.chat
        user = chat_member_update.new_chat_member.user
        old_status = chat_member_update.old_chat_member.status
        new_status = chat_member_update.new_chat_member.status

        logger.info(
            f"Chat member status change: {user.id} ({user.username or user.first_name}) "
            f"in {chat.id} from {old_status} to {new_status}"
        )

        # Перевіряємо чи це приєднання нового користувача
        if await ChatMemberHandler._is_user_joined(old_status, new_status):
            await ChatMemberHandler._handle_user_joined(update, context, user, chat)

        # Перевіряємо чи користувач покинув чат
        elif await ChatMemberHandler._is_user_left(old_status, new_status):
            await ChatMemberHandler._handle_user_left(update, context, user, chat)

        # Оновлюємо інформацію про користувача в БД
        await UserService.update_user_status(
            user_id=user.id,
            chat_id=chat.id,
            status=new_status,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )

    @staticmethod
    async def _is_user_joined(old_status: str, new_status: str) -> bool:
        """Перевіряє чи користувач приєднався до чату"""
        left_statuses = [
            ChatMemberStatus.LEFT,
            ChatMemberStatus.BANNED
        ]
        joined_statuses = [
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
            ChatMemberStatus.RESTRICTED
        ]

        return old_status in left_statuses and new_status in joined_statuses

    @staticmethod
    async def _is_user_left(old_status: str, new_status: str) -> bool:
        """Перевіряє чи користувач покинув чат"""
        joined_statuses = [
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
            ChatMemberStatus.RESTRICTED
        ]
        left_statuses = [
            ChatMemberStatus.LEFT,
            ChatMemberStatus.BANNED
        ]

        return old_status in joined_statuses and new_status in left_statuses

    @staticmethod
    async def _handle_user_joined(update: Update, context: ContextTypes.DEFAULT_TYPE, user, chat):
        """Обробляє приєднання нового користувача"""
        try:
            config = await ConfigService.get_active_config()
            if not config or not config.welcome_enabled:
                return

            # Додаємо користувача до бази даних
            chat_member = await UserService.add_user_to_chat(
                user_id=user.id,
                chat_id=chat.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                status=ChatMemberStatus.MEMBER
            )

            # Логуємо подію
            await ModerationService.log_action(
                action='join',
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                chat_id=chat.id,
                chat_title=chat.title,
                reason="Користувач приєднався до чату"
            )

            # Застосовуємо тимчасові обмеження якщо потрібно
            if config.restrict_new_members:
                await ChatMemberHandler._restrict_new_member(
                    context,
                    chat.id,
                    user.id,
                    config.restriction_time_minutes
                )

            # Відправляємо привітальне повідомлення
            await ChatMemberHandler._send_welcome_message(
                context,
                chat.id,
                user,
                config
            )

            # Перевіряємо чи потрібне схвалення адміністратора
            if config.require_approval:
                await ChatMemberHandler._request_admin_approval(
                    context,
                    config.admin_chat_id,
                    user,
                    chat
                )

        except Exception as e:
            logger.error(f"Error handling user joined: {e}")

    @staticmethod
    async def _handle_user_left(update: Update, context: ContextTypes.DEFAULT_TYPE, user, chat):
        """Обробляє вихід користувача з чату"""
        try:
            # Оновлюємо статус користувача
            await UserService.set_user_left(user.id, chat.id)

            # Логуємо подію
            await ModerationService.log_action(
                action='left',
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                chat_id=chat.id,
                chat_title=chat.title,
                reason="Користувач покинув чат"
            )

        except Exception as e:
            logger.error(f"Error handling user left: {e}")

    @staticmethod
    async def _send_welcome_message(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user, config):
        """Відправляє привітальне повідомлення"""
        try:
            # Форматуємо повідомлення
            welcome_text = format_welcome_message(
                template=config.greeting_template,
                user=user,
                rules=config.rules,
                instruction=config.instruction
            )

            # Відправляємо повідомлення
            message = await context.bot.send_message(
                chat_id=chat_id,
                text=welcome_text,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )

            # Закріплюємо повідомлення якщо потрібно
            if config.pin_welcome_message:
                await context.bot.pin_chat_message(
                    chat_id=chat_id,
                    message_id=message.message_id,
                    disable_notification=True
                )

            # Плануємо видалення повідомлення якщо потрібно
            if config.delete_welcome_after_minutes > 0:
                delete_time = config.delete_welcome_after_minutes * 60
                context.job_queue.run_once(
                    callback=ChatMemberHandler._delete_welcome_message,
                    when=delete_time,
                    data={
                        'chat_id': chat_id,
                        'message_id': message.message_id
                    },
                    name=f"delete_welcome_{chat_id}_{message.message_id}"
                )

            logger.info(f"Welcome message sent to {user.id} in chat {chat_id}")

        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")

    @staticmethod
    async def _delete_welcome_message(context: ContextTypes.DEFAULT_TYPE):
        """Видаляє привітальне повідомлення через певний час"""
        try:
            job_data = context.job.data
            await context.bot.delete_message(
                chat_id=job_data['chat_id'],
                message_id=job_data['message_id']
            )
            logger.info(f"Welcome message deleted: {job_data['message_id']}")
        except Exception as e:
            logger.error(f"Error deleting welcome message: {e}")

    @staticmethod
    async def _restrict_new_member(context: ContextTypes.DEFAULT_TYPE, chat_id: int, user_id: int, minutes: int):
        """Тимчасово обмежує нового користувача"""
        try:
            from telegram import ChatPermissions
            import datetime

            # Обмежуємо права користувача
            restricted_permissions = ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=False,
                can_send_polls=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False,
                can_change_info=False,
                can_invite_users=False,
                can_pin_messages=False
            )

            until_date = datetime.datetime.now() + datetime.timedelta(minutes=minutes)

            await context.bot.restrict_chat_member(
                chat_id=chat_id,
                user_id=user_id,
                permissions=restricted_permissions,
                until_date=until_date
            )

            logger.info(f"User {user_id} restricted for {minutes} minutes")

        except Exception as e:
            logger.error(f"Error restricting new member: {e}")

    @staticmethod
    async def _request_admin_approval(context: ContextTypes.DEFAULT_TYPE, admin_chat_id: int, user, chat):
        """Надсилає запит на схвалення нового користувача адміністраторам"""
        if not admin_chat_id:
            return

        try:
            from telegram import InlineKeyboardButton, InlineKeyboardMarkup

            approval_text = (
                f"🆕 **Новий учасник потребує схвалення:**\n\n"
                f"👤 Ім'я: {user.first_name} {user.last_name or ''}\n"
                f"🆔 Username: @{user.username or 'відсутній'}\n"
                f"🔢 ID: `{user.id}`\n"
                f"💬 Чат: {chat.title}\n\n"
                f"Схвалити участь цього користувача?"
            )

            keyboard = [
                [
                    InlineKeyboardButton("✅ Схвалити", callback_data=f"approve_{user.id}_{chat.id}"),
                    InlineKeyboardButton("❌ Відхилити", callback_data=f"reject_{user.id}_{chat.id}")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await context.bot.send_message(
                chat_id=admin_chat_id,
                text=approval_text,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

            logger.info(f"Admin approval requested for user {user.id}")

        except Exception as e:
            logger.error(f"Error requesting admin approval: {e}")

    @staticmethod
    async def handle_approval_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обробляє callback кнопок схвалення/відхилення"""
        query = update.callback_query
        await query.answer()

        try:
            # Парсимо дані з callback
            data_parts = query.data.split('_')
            action = data_parts[0]  # approve або reject
            user_id = int(data_parts[1])
            chat_id = int(data_parts[2])

            admin = query.from_user

            if action == 'approve':
                # Схвалюємо користувача
                await UserService.approve_user(user_id, chat_id)

                # Логуємо дію
                await ModerationService.log_action(
                    action='approve',
                    user_id=user_id,
                    chat_id=chat_id,
                    admin_user_id=admin.id,
                    admin_username=admin.username,
                    reason=f"Схвалено адміністратором {admin.username or admin.first_name}"
                )

                # Оновлюємо повідомлення
                await query.edit_message_text(
                    text=f"✅ Користувача схвалено адміністратором {admin.username or admin.first_name}",
                    parse_mode='Markdown'
                )

            elif action == 'reject':
                # Виключаємо користувача
                await context.bot.ban_chat_member(chat_id=chat_id, user_id=user_id)

                # Логуємо дію
                await ModerationService.log_action(
                    action='ban',
                    user_id=user_id,
                    chat_id=chat_id,
                    admin_user_id=admin.id,
                    admin_username=admin.username,
                    reason=f"Відхилено адміністратором {admin.username or admin.first_name}"
                )

                # Оновлюємо повідомлення
                await query.edit_message_text(
                    text=f"❌ Користувача відхилено та виключено адміністратором {admin.username or admin.first_name}",
                    parse_mode='Markdown'
                )

        except Exception as e:
            logger.error(f"Error handling approval callback: {e}")
            await query.edit_message_text("❌ Помилка при обробці запиту")