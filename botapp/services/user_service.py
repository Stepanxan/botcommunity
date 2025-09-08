# /home/user/Work/BotOneCommunity/tgmoderator/botapp/services/user_service.py
import logging
from typing import Optional
from django.utils import timezone
from telegram.constants import ChatMemberStatus

from ..models import ChatMember
from .base_service import BaseService

logger = logging.getLogger(__name__)


class UserService(BaseService):
    """Сервіс для роботи з користувачами чату"""

    @classmethod
    async def add_user_to_chat(
            cls,
            user_id: int,
            chat_id: int,
            username: Optional[str] = None,
            first_name: str = "",
            last_name: Optional[str] = None,
            status: str = ChatMemberStatus.MEMBER
    ) -> ChatMember:
        """Додає користувача до чату або оновлює існуючі дані"""

        def _add_user():
            chat_member, created = ChatMember.objects.get_or_create(
                user_id=user_id,
                chat_id=chat_id,
                defaults={
                    'username': username,
                    'first_name': first_name,
                    'last_name': last_name,
                    'status': status,
                    'joined_at': timezone.now(),
                    'is_approved': False,
                    'is_restricted': False,
                    'is_banned': False,
                }
            )

            if not created:
                # Оновлюємо дані існуючого користувача
                chat_member.username = username
                chat_member.first_name = first_name
                chat_member.last_name = last_name
                chat_member.status = status
                chat_member.last_activity = timezone.now()

                # Якщо користувач повертається, скидаємо деякі статуси
                if chat_member.left_at:
                    chat_member.left_at = None
                    chat_member.is_banned = False
                    chat_member.joined_at = timezone.now()

                chat_member.save()

            return chat_member

        chat_member = await cls._run_in_thread(_add_user)

        if chat_member:
            action = "створено" if chat_member.joined_at == timezone.now().replace(microsecond=0) else "оновлено"
            logger.info(f"User {user_id} {action} in chat {chat_id}")

        return chat_member

    @classmethod
    async def get_user_in_chat(cls, user_id: int, chat_id: int) -> Optional[ChatMember]:
        """Отримує інформацію про користувача в конкретному чаті"""

        def _get_user():
            try:
                return ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
            except ChatMember.DoesNotExist:
                return None

        return await cls._run_in_thread(_get_user)

    @classmethod
    async def update_user_status(
            cls,
            user_id: int,
            chat_id: int,
            status: str,
            username: Optional[str] = None,
            first_name: Optional[str] = None,
            last_name: Optional[str] = None
    ) -> Optional[ChatMember]:
        """Оновлює статус користувача в чаті"""

        def _update_status():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)

                chat_member.status = status
                chat_member.last_activity = timezone.now()

                if username is not None:
                    chat_member.username = username
                if first_name is not None:
                    chat_member.first_name = first_name
                if last_name is not None:
                    chat_member.last_name = last_name

                chat_member.save()
                return chat_member

            except ChatMember.DoesNotExist:
                logger.warning(f"Tried to update status for non-existent user {user_id} in chat {chat_id}")
                return None

        return await cls._run_in_thread(_update_status)

    @classmethod
    async def set_user_left(cls, user_id: int, chat_id: int) -> bool:
        """Позначає що користувач покинув чат"""

        def _set_left():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.status = ChatMemberStatus.LEFT
                chat_member.left_at = timezone.now()
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_set_left)

        if result:
            logger.info(f"User {user_id} marked as left chat {chat_id}")

        return result

    @classmethod
    async def approve_user(cls, user_id: int, chat_id: int) -> bool:
        """Схвалює користувача адміністратором"""

        def _approve_user():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.is_approved = True
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_approve_user)

        if result:
            logger.info(f"User {user_id} approved in chat {chat_id}")

        return result

    @classmethod
    async def restrict_user(cls, user_id: int, chat_id: int, until_date=None) -> bool:
        """Обмежує користувача"""

        def _restrict_user():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.is_restricted = True
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_restrict_user)

        if result:
            logger.info(f"User {user_id} restricted in chat {chat_id}")

        return result

    @classmethod
    async def unrestrict_user(cls, user_id: int, chat_id: int) -> bool:
        """Знімає обмеження з користувача"""

        def _unrestrict_user():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.is_restricted = False
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_unrestrict_user)

        if result:
            logger.info(f"User {user_id} unrestricted in chat {chat_id}")

        return result

    @classmethod
    async def ban_user(cls, user_id: int, chat_id: int) -> bool:
        """Блокує користувача"""

        def _ban_user():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.is_banned = True
                chat_member.status = ChatMemberStatus.KICKED
                chat_member.left_at = timezone.now()
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_ban_user)

        if result:
            logger.info(f"User {user_id} banned in chat {chat_id}")

        return result

    @classmethod
    async def unban_user(cls, user_id: int, chat_id: int) -> bool:
        """Розблоковує користувача"""

        def _unban_user():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.is_banned = False
                chat_member.status = ChatMemberStatus.MEMBER
                chat_member.left_at = None
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_unban_user)

        if result:
            logger.info(f"User {user_id} unbanned in chat {chat_id}")

        return result

    @classmethod
    async def increment_message_count(cls, user_id: int, chat_id: int) -> bool:
        """Збільшує лічильник повідомлень користувача"""

        def _increment_count():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.message_count += 1
                chat_member.last_activity = timezone.now()
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        return await cls._run_in_thread(_increment_count)

    @classmethod
    async def increment_warning_count(cls, user_id: int, chat_id: int) -> int:
        """Збільшує лічильник попереджень та повертає новий рахунок"""

        def _increment_warnings():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.warning_count += 1
                chat_member.save()
                return chat_member.warning_count
            except ChatMember.DoesNotExist:
                return 0

        result = await cls._run_in_thread(_increment_warnings)

        if result > 0:
            logger.info(f"User {user_id} warning count increased to {result} in chat {chat_id}")

        return result

    @classmethod
    async def reset_warnings(cls, user_id: int, chat_id: int) -> bool:
        """Скидає лічильник попереджень"""

        def _reset_warnings():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                chat_member.warning_count = 0
                chat_member.save()
                return True
            except ChatMember.DoesNotExist:
                return False

        result = await cls._run_in_thread(_reset_warnings)

        if result:
            logger.info(f"User {user_id} warnings reset in chat {chat_id}")

        return result

    @classmethod
    async def get_user_stats(cls, user_id: int, chat_id: int) -> dict:
        """Отримує статистику користувача"""

        def _get_stats():
            try:
                chat_member = ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
                return {
                    'message_count': chat_member.message_count,
                    'warning_count': chat_member.warning_count,
                    'joined_at': chat_member.joined_at,
                    'last_activity': chat_member.last_activity,
                    'status': chat_member.status,
                    'is_approved': chat_member.is_approved,
                    'is_restricted': chat_member.is_restricted,
                    'is_banned': chat_member.is_banned,
                }
            except ChatMember.DoesNotExist:
                return {}

        return await cls._run_in_thread(_get_stats)

    @classmethod
    async def get_chat_members_count(cls, chat_id: int) -> dict:
        """Отримує статистику по кількості учасників чату"""

        def _get_count():
            from django.db.models import Q

            total = ChatMember.objects.filter(chat_id=chat_id).count()
            active = ChatMember.objects.filter(
                chat_id=chat_id,
                status__in=[ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
            ).count()
            restricted = ChatMember.objects.filter(chat_id=chat_id, is_restricted=True).count()
            banned = ChatMember.objects.filter(chat_id=chat_id, is_banned=True).count()
            pending_approval = ChatMember.objects.filter(
                chat_id=chat_id,
                is_approved=False,
                status=ChatMemberStatus.MEMBER
            ).count()

            return {
                'total': total,
                'active': active,
                'restricted': restricted,
                'banned': banned,
                'pending_approval': pending_approval
            }

        return await cls._run_in_thread(_get_count)