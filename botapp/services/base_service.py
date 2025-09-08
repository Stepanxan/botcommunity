import asyncio
import functools
from typing import Any
from concurrent.futures import ThreadPoolExecutor


class BaseService:
    """Базовий клас для всіх сервісів"""

    _executor = ThreadPoolExecutor(max_workers=10)

    @classmethod
    async def _run_in_thread(cls, func, *args, **kwargs) -> Any:
        """Виконує синхронну функцію в окремому потоці"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            cls._executor,
            functools.partial(func, *args, **kwargs)
        )