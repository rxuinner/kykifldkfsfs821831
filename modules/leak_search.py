import asyncio
import aiohttp
import hashlib
import json
import logging
from pathlib import Path


class LeakSearchEngine:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()
        self.local_db_path = Path("data/leaks")
        self.local_db_path.mkdir(parents=True, exist_ok=True)

    async def check_hibp(self, email: str):
        """Заглушка для HIBP - сервис стал платным"""
        return ["⚠️ HIBP проверка временно недоступна (сервис стал платным)"]

    async def check_leaklookup(self, email: str):
        """Проверка через LeakLookup API (бесплатный аналог)"""
        results = []
        try:
            # LeakLookup предлагает бесплатный план
            url = f"https://leak-lookup.com/api/search"
            payload = {
                'key': 'fc448cdcacf980000b25a831f7fd4228',  # Получить на leak-lookup.com
                'type': 'email',
                'query': email
            }

            async with self.session.post(url, data=payload, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success') and data.get('message'):
                        results.append(f"🔓 LeakLookup: {data['message']}")

        except Exception as e:
            self.logger.error(f"Ошибка LeakLookup: {e}")

        return results

    async def check_dehashed_free(self, query: str):
        """Бесплатные методы проверки утечек"""
        results = []
        try:
            # Поиск в открытых репозиториях с утечками
            github_urls = [
                f"https://github.com/search?q={query}+password+leak",
                f"https://github.com/search?q={query}+database+dump",
                f"https://github.com/search?q={query}+breach+data",
            ]

            for github_url in github_urls:
                try:
                    async with self.session.get(github_url, timeout=10) as response:
                        if response.status == 200:
                            text = await response.text()
                            if any(keyword in text.lower() for keyword in ['password', 'leak', 'breach', 'dump']):
                                results.append(f"🔍 Возможная утечка на GitHub")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка бесплатной проверки утечек: {e}")

        return results

    async def check_pastebin_dumps(self, email: str):
        """Поиск в Pastebin и аналогичных сервисах"""
        results = []
        try:
            paste_sites = [
                f"https://psbdmp.ws/api/search/{email}",
                f"https://www.google.com/search?q=%22{email}%22+site:pastebin.com",
            ]

            for site in paste_sites:
                try:
                    async with self.session.get(site, timeout=8) as response:
                        if response.status == 200:
                            text = await response.text()
                            if email in text:
                                results.append(f"📝 Упоминание в Paste-сервисах")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка проверки Pastebin: {e}")

        return results

    async def check_dehashed(self, query: str):
        """Поиск через Dehashed-style методы (агрегирование открытых источников)"""
        self.logger.info(f"Dehashed-поиск для {query}")
        results = []

        try:
            # Эмуляция поиска по открытым утечкам
            search_patterns = [
                f"https://api.dehashed.com/search?query={query}",
                f"https://leak-lookup.com/api/search?type=email&query={query}",
            ]

            for pattern in search_patterns:
                try:
                    async with self.session.get(pattern, timeout=15) as response:
                        if response.status == 200:
                            data = await response.text()
                            if query.lower() in data.lower():
                                results.append(f"🔓 Найдено в открытых утечках: {pattern.split('?')[0]}")
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка Dehashed: {e}")

        return results

    async def check_local_databases(self, query: str):
        """Поиск по локальным базам утечек (требует предварительной загрузки)"""
        self.logger.info(f"Поиск в локальных БД для {query}")
        results = []

        try:
            # Проверяем существующие локальные файлы с утечками
            local_dbs = list(self.local_db_path.glob("*.txt"))

            for db_file in local_dbs[:3]:  # Ограничим проверку
                try:
                    with open(db_file, 'r', encoding='utf-8', errors='ignore') as f:
                        for line_num, line in enumerate(f, 1):
                            if query.lower() in line.lower():
                                results.append(f"📁 Локальная БД: {db_file.name} (строка {line_num})")
                                break
                except Exception as e:
                    self.logger.error(f"Ошибка чтения {db_file}: {e}")

        except Exception as e:
            self.logger.error(f"Ошибка локального поиска: {e}")

        return results

    async def check_social_media_leaks(self, username: str):
        """Специализированный поиск утечек из социальных сетей"""
        self.logger.info(f"Поиск утечек соцсетей для {username}")
        results = []

        # Известные дампы социальных сетей (примеры)
        social_leak_sources = [
            f"https://github.com/search?q={username}+leak",
            f"https://github.com/search?q={username}+dump",
            f"https://www.google.com/search?q=%22{username}%22+leak+data",
        ]

        try:
            for source in social_leak_sources:
                try:
                    async with self.session.get(source, timeout=10) as response:
                        if response.status == 200:
                            text = await response.text()
                            if any(keyword in text.lower() for keyword in ['leak', 'dump', 'breach', 'password']):
                                results.append(f"📱 Возможная утечка: {source.split('?')[0]}")
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка поиска утечек соцсетей: {e}")

        return results

    async def comprehensive_leak_search(self, query: str):
        """Комплексный поиск по всем источникам утечек"""
        self.logger.info(f"Комплексный поиск утечек для {query}")

        # Определяем тип запроса (email/username)
        is_email = '@' in query

        tasks = []

        if is_email:
            tasks.extend([
                self.check_dehashed_free(query),
                self.check_pastebin_dumps(query),
                self.check_leaklookup(query),  # Если получите API ключ
                self.check_local_databases(query),
                self.check_social_media_leaks(query),
            ])
        else:
            tasks.extend([
                self.check_social_media_leaks(query),
                self.check_local_databases(query),
                self.check_dehashed_free(query),
            ])

        # Параллельный запуск всех проверок
        all_results = await asyncio.gather(*tasks)

        # Объединяем результаты
        combined_results = []
        for result_list in all_results:
            combined_results.extend(result_list)

        if not combined_results:
            combined_results.append("✅ Данные не найдены в известных утечках")
        else:
            combined_results.append("\n💡 *Примечание:* HIBP проверка недоступна (сервис стал платным)")

        return combined_results

    async def close(self):
        await self.session.close()


# Глобальная функция для использования в других модулях
_leak_engine = None


async def get_leak_engine():
    global _leak_engine
    if _leak_engine is None:
        _leak_engine = LeakSearchEngine()
    return _leak_engine


async def search_leaks(query: str):
    engine = await get_leak_engine()
    return await engine.comprehensive_leak_search(query)