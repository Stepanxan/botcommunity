import logging
from typing import Optional, Dict, Any
from django.utils import timezone
from ..models import ModerationLog
from .base_service import BaseService

logger = logging.getLogger(__name__)


class ModerationService(BaseService):
    """Сервіс для модерації та логування дій"""

    @classmethod
    async def log_action(
            cls,
            action: str,
            user_id: Optional[int] = None,
            username: Optional[str] = None,
            first_name: Optional[str] = None,
            chat_id: Optional[int] = None,
            chat_title: Optional[str] = None,
            admin_user_id: Optional[int] = None,
            admin_username: Optional[str] = None,
            reason: Optional[str] = None,
            message_text: Optional[str] = None,
            extra_data: Optional[Dict[str, Any]] = None
    ) -> ModerationLog:
        """Логує дію модерації"""

        def _log_action():
            log_entry = ModerationLog.objects.create(
                user_id=user_id,
                username=username,
                first_name=first_name,
                action=action,
                reason=reason,
                message_text=message_text,
                chat_id=chat_id,
                chat_title=chat_title,
                admin_user_id=admin_user_id,
                admin_username=admin_username,
                extra_data=extra_data or {},
                created_at=timezone.now()
            )
            return log_entry

        log_entry = await cls._run_in_thread(_log_action)

        logger.info(
            f"Moderation action logged: {action} for user {user_id} "
            f"in chat {chat_id} by admin {admin_user_id}"
        )

        return log_entry

    @classmethod
    async def get_user_logs(
            cls,
            user_id: int,
            chat_id: Optional[int] = None,
            limit: int = 50
    ) -> list:
        """Отримує логи дій конкретного користувача"""

        def _get_logs():
            queryset = ModerationLog.objects.filter(user_id=user_id)

            if chat_id:
                queryset = queryset.filter(chat_id=chat_id)

            return list(queryset.order_by('-created_at')[:limit])

        return await cls._run_in_thread(_get_logs)

    @classmethod
    async def get_chat_logs(cls, chat_id: int, limit: int = 100) -> list:
        """Отримує логи дій в конкретному чаті"""

        def _get_logs():
            return list(
                ModerationLog.objects.filter(chat_id=chat_id)
                .order_by('-created_at')[:limit]
            )

        return await cls._run_in_thread(_get_logs)

    @classmethod
    async def get_admin_logs(
            cls,
            admin_user_id: int,
            chat_id: Optional[int] = None,
            limit: int = 50
    ) -> list:
        """Отримує логи дій конкретного адміністратора"""

        def _get_logs():
            queryset = ModerationLog.objects.filter(admin_user_id=admin_user_id)

            if chat_id:
                queryset = queryset.filter(chat_id=chat_id)

            return list(queryset.order_by('-created_at')[:limit])

        return await cls._run_in_thread(_get_logs)

    @classmethod
    async def get_logs_by_action(
            cls,
            action: str,
            chat_id: Optional[int] = None,
            limit: int = 100
    ) -> list:
        """Отримує логи конкретного типу дії"""

        def _get_logs():
            queryset = ModerationLog.objects.filter(action=action)

            if chat_id:
                queryset = queryset.filter(chat_id=chat_id)

            return list(queryset.order_by('-created_at')[:limit])

        return await cls._run_in_thread(_get_logs)

    @classmethod
    async def get_recent_logs(cls, chat_id: Optional[int] = None, hours: int = 24) -> list:
        """Отримує останні логи за вказаний період"""

        def _get_logs():
            from datetime import timedelta

            since_time = timezone.now() - timedelta(hours=hours)
            queryset = ModerationLog.objects.filter(created_at__gte=since_time)

            if chat_id:
                queryset = queryset.filter(chat_id=chat_id)

            return list(queryset.order_by('-created_at'))

        return await cls._run_in_thread(_get_logs)

    @classmethod
    async def get_moderation_stats(cls, chat_id: Optional[int] = None) -> Dict[str, Any]:
        """Отримує статистику модерації"""

        def _get_stats():
            from django.db.models import Count
            from datetime import timedelta

            queryset = ModerationLog.objects.all()

            if chat_id:
                queryset = queryset.filter(chat_id=chat_id)

            # Загальна статистика
            total_actions = queryset.count()

            # Статистика по типам дій
            actions_stats = dict(
                queryset.values('action')
                .annotate(count=Count('action'))
                .values_list('action', 'count')
            )

            # Статистика за останній день
            day_ago = timezone.now() - timedelta(days=1)
            today_actions = queryset.filter(created_at__gte=day_ago).count()

            # Статистика за останній тиждень
            week_ago = timezone.now() - timedelta(days=7)
            week_actions = queryset.filter(created_at__gte=week_ago).count()

            # Топ адміністраторів по кількості дій
            top_admins = list(
                queryset.exclude(admin_user_id__isnull=True)
                .values('admin_username', 'admin_user_id')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            )

            return {
                'total_actions': total_actions,
                'actions_by_type': actions_stats,
                'today_actions': today_actions,
                'week_actions': week_actions,
                'top_admins': top_admins
            }

        return await cls._run_in_thread(_get_stats)

    @classmethod
    async def clean_old_logs(cls, days_to_keep: int = 90) -> int:
        """Видаляє старі логи"""

        def _clean_logs():
            from datetime import timedelta

            cutoff_date = timezone.now() - timedelta(days=days_to_keep)
            deleted_count, _ = ModerationLog.objects.filter(
                created_at__lt=cutoff_date
            ).delete()

            return deleted_count

        deleted_count = await cls._run_in_thread(_clean_logs)

        if deleted_count > 0:
            logger.info(f"Cleaned {deleted_count} old log entries")

        return deleted_count