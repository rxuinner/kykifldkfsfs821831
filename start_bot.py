import logging
import sys
import os

# Добавляем текущую директорию в путь
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


async def main():
    try:
        # Проверяем наличие токена
        try:
            import config_secrets
            if not hasattr(config_secrets, 'BOT_TOKEN') or config_secrets.BOT_TOKEN == "ВАШ_ТОКЕН_БОТА":
                print("❌ ERROR: Заполните BOT_TOKEN в config_secrets.py")
                return
        except ImportError:
            print("❌ ERROR: Создайте файл config_secrets.py с BOT_TOKEN")
            return

        # Импортируем бота после проверки
        from main import OSINTSuperBot

        print("🚀 Запуск OSINT бота...")
        bot = OSINTSuperBot(config_secrets.BOT_TOKEN)
        await bot.run()

    except ImportError as e:
        print(f"❌ Ошибка импорта: {e}")
        print("📦 Установите недостающие модули: pip install -r requirements.txt")
    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())