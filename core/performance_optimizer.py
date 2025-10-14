import asyncio
import time
import logging
from dataclasses import dataclass
from typing import List, Dict, Any
import aiohttp
import psutil
import os


@dataclass
class RequestMetrics:
    url: str
    start_time: float
    end_time: float = 0
    success: bool = False
    response_size: int = 0
    error: str = ""


class PerformanceOptimizer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.metrics: List[RequestMetrics] = []
        self.concurrency_limits = {
            'default': 5,
            'social_media': 3,
            'leak_search': 2,
            'domain_analysis': 4
        }

    async def rate_limited_gather(self, tasks: List, category: str = 'default', delay: float = 0.1):
        """Выполнение задач с ограничением скорости и приоритетами"""
        semaphore = asyncio.Semaphore(self.concurrency_limits.get(category, 5))

        async def rate_limited_task(task):
            async with semaphore:
                await asyncio.sleep(delay)  # Задержка между запросами
                return await task

        return await asyncio.gather(*[rate_limited_task(task) for task in tasks], return_exceptions=True)

    async def smart_request(self, session: aiohttp.ClientSession, url: str,
                            method: str = 'GET', **kwargs) -> Dict[str, Any]:
        """Умный HTTP запрос с метриками и повторными попытками"""
        metrics = RequestMetrics(url=url, start_time=time.time())

        try:
            # Настройка таймаутов по умолчанию
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            if 'timeout' not in kwargs:
                kwargs['timeout'] = timeout

            # Добавление случайного User-Agent
            if 'headers' not in kwargs:
                kwargs['headers'] = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }

            # Выполнение запроса с повторными попытками
            for attempt in range(3):
                try:
                    async with session.request(method, url, **kwargs) as response:
                        metrics.end_time = time.time()
                        metrics.response_size = len(await response.read())

                        if response.status == 200:
                            metrics.success = True
                            self.metrics.append(metrics)
                            return {
                                'success': True,
                                'status': response.status,
                                'data': await response.text(),
                                'response_time': metrics.end_time - metrics.start_time,
                                'size': metrics.response_size
                            }
                        elif response.status in [429, 503]:  # Rate limiting
                            wait_time = (attempt + 1) * 2
                            self.logger.warning(f"Rate limit для {url}, ожидание {wait_time}сек")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            metrics.error = f"HTTP {response.status}"
                            break

                except asyncio.TimeoutError:
                    metrics.error = f"Timeout (попытка {attempt + 1})"
                    if attempt < 2:
                        await asyncio.sleep(1)
                    continue
                except Exception as e:
                    metrics.error = str(e)
                    break

            metrics.end_time = time.time()
            self.metrics.append(metrics)
            return {
                'success': False,
                'error': metrics.error,
                'response_time': metrics.end_time - metrics.start_time
            }

        except Exception as e:
            metrics.end_time = time.time()
            metrics.error = str(e)
            self.metrics.append(metrics)
            return {
                'success': False,
                'error': str(e),
                'response_time': metrics.end_time - metrics.start_time
            }

    def get_performance_stats(self) -> Dict[str, Any]:
        """Получение статистики производительности"""
        if not self.metrics:
            return {}

        successful_requests = [m for m in self.metrics if m.success]
        failed_requests = [m for m in self.metrics if not m.success]

        response_times = [m.end_time - m.start_time for m in successful_requests]

        return {
            'total_requests': len(self.metrics),
            'successful_requests': len(successful_requests),
            'failed_requests': len(failed_requests),
            'success_rate': len(successful_requests) / len(self.metrics) if self.metrics else 0,
            'avg_response_time': sum(response_times) / len(response_times) if response_times else 0,
            'max_response_time': max(response_times) if response_times else 0,
            'min_response_time': min(response_times) if response_times else 0,
            'total_data_transferred': sum(m.response_size for m in self.metrics),
            'common_errors': [m.error for m in failed_requests[:5]]
        }

    def get_system_stats(self) -> Dict[str, Any]:
        """Получение системной статистики"""
        try:
            process = psutil.Process(os.getpid())
            memory_info = process.memory_info()

            return {
                'memory_usage_mb': memory_info.rss / 1024 / 1024,
                'cpu_percent': process.cpu_percent(),
                'threads_count': process.num_threads(),
                'system_memory_percent': psutil.virtual_memory().percent,
                'system_cpu_percent': psutil.cpu_percent()
            }
        except Exception as e:
            self.logger.error(f"Ошибка получения системной статистики: {e}")
            return {}

    async def optimize_module_loading(self):
        """Оптимизация загрузки модулей"""
        # Ленивая загрузка тяжелых модулей
        import importlib
        heavy_modules = ['matplotlib', 'pandas', 'networkx']

        for module in heavy_modules:
            try:
                importlib.import_module(module)
                self.logger.info(f"Модуль {module} загружен для оптимизации")
            except ImportError as e:
                self.logger.warning(f"Модуль {module} недоступен: {e}")

    def clear_metrics(self):
        """Очистка собранных метрик"""
        self.metrics.clear()


# Глобальный экземпляр оптимизатора
_performance_optimizer = None


async def get_performance_optimizer():
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = PerformanceOptimizer()
    return _performance_optimizer