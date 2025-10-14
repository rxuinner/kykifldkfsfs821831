import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("osint_bot.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# Токен бота Telegram (замени на свой)
BOT_TOKEN = "8075570294:AAFqh6QM-VrcM554nzid83r1lHYG_y5d8es"

# Настройки запросов
REQUEST_TIMEOUT = 30
MAX_CONCURRENT_REQUESTS = 5

# Списки целевых ресурсов (будут пополняться)
SOCIAL_MEDIA_SITES = ['vk.com', 'facebook.com', 'instagram.com', 'twitter.com', 'ok.ru']
PROFESSIONAL_SITES = ['github.com', 'linkedin.com', 'habr.com']