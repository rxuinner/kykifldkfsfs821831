#!/usr/bin/env python3
import asyncio
import logging
from main import OSINTSuperBot
from core.cache_manager import get_cache_manager
from core.error_handler import get_error_handler


async def setup_bot():
    """Настройка и запуск бота"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    logger = logging.getLogger(__name__)

    try:
        # Инициализация системных компонентов
        cache_manager = await get_cache_manager()
        error_handler = await get_error_handler()

        # Очистка старых данных при запуске
        await cache_manager.cleanup_expired_cache()
        await error_handler.cleanup_old_errors(days=7)

        logger.info("Системные компоненты инициализированы")

        # Запуск бота
        bot = OSINTSuperBot("8075570294:AAFqh6QM-VrcM554nzid83r1lHYG_y5d8es")
        logger.info("OSINT Super Bot запускается...")

        return bot

    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")
        raise


async def main():
    """Главная функция"""
    bot = await setup_bot()
    await bot.run()


if __name__ == "__main__":
    asyncio.run(main())