# /home/user/Work/BotOneCommunity/tgmoderator/botapp/services/config_service.py
import logging
from typing import Optional
from ..models import BotConfig
from .base_service import BaseService

logger = logging.getLogger(__name__)


class ConfigService(BaseService):
    """Сервіс для роботи з конфігурацією бота"""

    @classmethod
    async def get_active_config(cls) -> Optional[BotConfig]:
        """Отримує активну конфігурацію бота"""

        def _get_config():
            try:
                return BotConfig.objects.filter(is_active=True).first()
            except Exception as e:
                logger.error(f"Error getting active config: {e}")
                return None

        return await cls._run_in_thread(_get_config)

    @classmethod
    async def get_config_by_id(cls, config_id: int) -> Optional[BotConfig]:
        """Отримує конфігурацію за ID"""

        def _get_config():
            try:
                return BotConfig.objects.get(id=config_id)
            except BotConfig.DoesNotExist:
                return None
            except Exception as e:
                logger.error(f"Error getting config by id {config_id}: {e}")
                return None

        return await cls._run_in_thread(_get_config)

    @classmethod
    async def create_default_config(cls) -> BotConfig:
        """Створює конфігурацію за замовчуванням"""

        def _create_config():
            config = BotConfig.objects.create(
                name="Default Configuration",
                is_active=True
            )
            return config

        config = await cls._run_in_thread(_create_config)
        logger.info(f"Created default config: {config.id}")
        return config

    @classmethod
    async def update_config(cls, config_id: int, **kwargs) -> Optional[BotConfig]:
        """Оновлює конфігурацію"""

        def _update_config():
            try:
                config = BotConfig.objects.get(id=config_id)
                for key, value in kwargs.items():
                    if hasattr(config, key):
                        setattr(config, key, value)
                config.save()
                return config
            except BotConfig.DoesNotExist:
                return None
            except Exception as e:
                logger.error(f"Error updating config {config_id}: {e}")
                return None

        return await cls._run_in_thread(_update_config)

    @classmethod
    async def set_active_config(cls, config_id: int) -> bool:
        """Встановлює активну конфігурацію"""

        def _set_active():
            try:
                # Спочатку деактивуємо всі конфігурації
                BotConfig.objects.update(is_active=False)

                # Потім активуємо потрібну
                config = BotConfig.objects.get(id=config_id)
                config.is_active = True
                config.save()
                return True
            except BotConfig.DoesNotExist:
                return False
            except Exception as e:
                logger.error(f"Error setting active config {config_id}: {e}")
                return False

        result = await cls._run_in_thread(_set_active)

        if result:
            logger.info(f"Config {config_id} set as active")

        return result

    @classmethod
    async def get_all_configs(cls) -> list:
        """Отримує всі конфігурації"""

        def _get_all():
            return list(BotConfig.objects.all().order_by('-is_active', '-created_at'))

        return await cls._run_in_thread(_get_all)

    @classmethod
    async def delete_config(cls, config_id: int) -> bool:
        """Видаляє конфігурацію (якщо вона не активна)"""

        def _delete_config():
            try:
                config = BotConfig.objects.get(id=config_id)
                if config.is_active:
                    return False  # Не можна видалити активну конфігурацію
                config.delete()
                return True
            except BotConfig.DoesNotExist:
                return False
            except Exception as e:
                logger.error(f"Error deleting config {config_id}: {e}")
                return False

        result = await cls._run_in_thread(_delete_config)

        if result:
            logger.info(f"Config {config_id} deleted")

        return result