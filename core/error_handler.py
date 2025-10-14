import logging
import asyncio
import traceback
from datetime import datetime
from typing import Dict, Any, Optional
import aiohttp
from telegram import Update
from telegram.ext import ContextTypes


class ErrorHandler:
    def __init__(self, log_file: str = "data/errors.log"):
        self.logger = logging.getLogger(__name__)
        self.log_file = log_file
        self.error_stats = {}

        # Настройка расширенного логирования
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s\n%(pathname)s:%(lineno)d\n'
        ))
        self.logger.addHandler(file_handler)

    async def handle_async_error(self, error: Exception, context: Dict[str, Any] = None):
        """Обработка асинхронных ошибок"""
        error_id = self._generate_error_id()

        error_info = {
            'error_id': error_id,
            'timestamp': datetime.now().isoformat(),
            'error_type': type(error).__name__,
            'error_message': str(error),
            'traceback': traceback.format_exc(),
            'context': context or {}
        }

        # Логирование ошибки
        self.logger.error(f"Error {error_id}: {error}", exc_info=True)

        # Обновление статистики
        self._update_error_stats(type(error).__name__)

        # Сохранение деталей ошибки
        await self._save_error_details(error_info)

        return error_info

    async def handle_telegram_error(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ошибок Telegram бота"""
        try:
            error = context.error
            error_id = self._generate_error_id()

            # Сбор информации об обновлении
            update_info = {}
            if update and update.effective_message:
                update_info = {
                    'chat_id': update.effective_chat.id if update.effective_chat else None,
                    'user_id': update.effective_user.id if update.effective_user else None,
                    'message_text': update.effective_message.text,
                    'message_id': update.effective_message.message_id
                }

            error_info = {
                'error_id': error_id,
                'timestamp': datetime.now().isoformat(),
                'error_type': type(error).__name__,
                'error_message': str(error),
                'traceback': traceback.format_exc(),
                'update_info': update_info,
                'context': {
                    'user_data': dict(context.user_data) if context.user_data else {},
                    'chat_data': dict(context.chat_data) if context.chat_data else {},
                }
            }

            self.logger.error(f"Telegram Error {error_id}", exc_info=True)
            self._update_error_stats(f"Telegram_{type(error).__name__}")

            await self._save_error_details(error_info)

            # Отправка сообщения пользователю
            if update and update.effective_chat:
                friendly_message = self._get_friendly_error_message(error)
                await update.effective_chat.send_message(
                    f"❌ Произошла ошибка. ID ошибки: `{error_id}`\n\n{friendly_message}",
                    parse_mode='Markdown'
                )

            return error_info

        except Exception as e:
            self.logger.critical(f"Критическая ошибка в обработчике ошибок: {e}")

    async def handle_network_error(self, error: Exception, url: str, method: str = "GET"):
        """Специализированная обработка сетевых ошибок"""
        error_info = await self.handle_async_error(error, {
            'url': url,
            'method': method,
            'error_category': 'network'
        })

        # Дополнительная логика для сетевых ошибок
        if isinstance(error, (aiohttp.ClientError, asyncio.TimeoutError)):
            self.logger.warning(f"Сетевая ошибка для {url}: {error}")

        return error_info

    async def handle_parsing_error(self, error: Exception, source: str, data_sample: str = ""):
        """Обработка ошибок парсинга"""
        error_info = await self.handle_async_error(error, {
            'source': source,
            'data_sample': data_sample[:200],  # Ограничим объем
            'error_category': 'parsing'
        })

        return error_info

    def _generate_error_id(self) -> str:
        """Генерация уникального ID ошибки"""
        from uuid import uuid4
        return str(uuid4())[:8]

    def _update_error_stats(self, error_type: str):
        """Обновление статистики ошибок"""
        if error_type not in self.error_stats:
            self.error_stats[error_type] = 0
        self.error_stats[error_type] += 1

    async def _save_error_details(self, error_info: Dict[str, Any]):
        """Сохранение деталей ошибки в файл"""
        try:
            import json
            from pathlib import Path

            errors_dir = Path("data/errors")
            errors_dir.mkdir(parents=True, exist_ok=True)

            error_file = errors_dir / f"error_{error_info['error_id']}.json"

            async with aiofiles.open(error_file, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(error_info, indent=2, ensure_ascii=False))

        except Exception as e:
            self.logger.error(f"Ошибка сохранения деталей ошибки: {e}")

    def _get_friendly_error_message(self, error: Exception) -> str:
        """Получение понятного пользователю сообщения об ошибке"""
        error_type = type(error).__name__

        friendly_messages = {
            'ConnectionError': 'Проблемы с подключением к интернету. Проверьте соединение.',
            'TimeoutError': 'Превышено время ожидания ответа от сервера.',
            'RateLimitException': 'Превышен лимит запросов. Попробуйте позже.',
            'NotFound': 'Запрашиваемый ресурс не найден.',
            'PermissionError': 'Недостаточно прав для выполнения операции.',
            'ValueError': 'Некорректные данные в запросе.',
            'KeyError': 'Отсутствует необходимая информация.',
        }

        return friendly_messages.get(error_type,
                                     'Произошла непредвиденная ошибка. Мы уже работаем над её устранением.')

    def get_error_statistics(self) -> Dict[str, Any]:
        """Получение статистики ошибок"""
        total_errors = sum(self.error_stats.values())

        return {
            'total_errors': total_errors,
            'error_types': self.error_stats,
            'most_common_error': max(self.error_stats.items(), key=lambda x: x[1]) if self.error_stats else None,
            'error_rate_per_hour': self._calculate_error_rate()
        }

    def _calculate_error_rate(self) -> float:
        """Расчет частоты ошибок"""
        # Здесь можно добавить логику расчета частоты ошибок по времени
        return 0.0

    async def cleanup_old_errors(self, days: int = 7):
        """Очистка старых ошибок"""
        try:
            from pathlib import Path
            import os
            from datetime import datetime, timedelta

            errors_dir = Path("data/errors")
            cutoff_time = datetime.now() - timedelta(days=days)

            for error_file in errors_dir.glob("error_*.json"):
                file_time = datetime.fromtimestamp(error_file.stat().st_mtime)
                if file_time < cutoff_time:
                    error_file.unlink()

            self.logger.info(f"Очищены старые файлы ошибок (старше {days} дней)")

        except Exception as e:
            self.logger.error(f"Ошибка очистки старых ошибок: {e}")


# Глобальный экземпляр обработчика ошибок
_error_handler = None


async def get_error_handler():
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler