import asyncio
import aiohttp
import logging
from datetime import datetime
import json


class ArchiveSearchEngine:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

    async def search_web_archives(self, url: str):
        """Поиск в веб-архивах"""
        self.logger.info(f"Поиск в архивах для: {url}")
        results = []

        try:
            results.append(f"📚 *Поиск в веб-архивах:* `{url}`")

            # Проверка в различных архивах
            tasks = [
                self.check_wayback_machine(url),
                self.check_archive_is(url),
                self.check_webcite(url),
                self.check_other_archives(url),
            ]

            archive_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result_list in archive_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка поиска в архивах: {e}")
            results.append(f"❌ Ошибка поиска: {str(e)}")

        return results

    async def check_wayback_machine(self, url: str):
        """Проверка в Wayback Machine (archive.org)"""
        results = []
        try:
            wayback_url = f"https://web.archive.org/cdx/search/cdx?url={url}&output=json"

            async with self.session.get(wayback_url, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()

                    if len(data) > 1:  # Первая строка - заголовки
                        snapshots = len(data) - 1
                        results.append(f"🕒 *Wayback Machine:* {snapshots} снимков")

                        # Получаем информацию о первых снимках
                        for i, snapshot in enumerate(data[1:6]):  # Первые 5 снимков
                            if len(snapshot) >= 3:
                                timestamp = snapshot[1]
                                original_url = snapshot[2]
                                view_url = f"https://web.archive.org/web/{timestamp}/{original_url}"
                                results.append(f"   • [{timestamp}]({view_url})")
                    else:
                        results.append("   • Wayback Machine: снимков не найдено")
                else:
                    results.append("   • Wayback Machine: недоступен")

        except Exception as e:
            results.append("   • Wayback Machine: ошибка запроса")

        return results

    async def check_archive_is(self, url: str):
        """Проверка в archive.is"""
        results = []
        try:
            archive_is_url = f"https://archive.is/?url={url}"

            async with self.session.get(archive_is_url, timeout=10, allow_redirects=True) as response:
                if response.status == 200:
                    final_url = str(response.url)
                    if 'archive.is' in final_url and url not in final_url:
                        results.append(f"📖 *archive.is:* [архивная копия]({final_url})")
                    else:
                        results.append("   • archive.is: снимков не найдено")
                else:
                    results.append("   • archive.is: недоступен")

        except Exception as e:
            results.append("   • archive.is: ошибка запроса")

        return results

    async def check_webcite(self, url: str):
        """Проверка в WebCite (если доступен)"""
        results = []
        try:
            webcite_url = f"http://www.webcitation.org/query?url={url}"

            async with self.session.get(webcite_url, timeout=10) as response:
                if response.status == 200:
                    text = await response.text()
                    if 'has been archived' in text:
                        results.append("   • WebCite: архивная копия существует")
                    else:
                        results.append("   • WebCite: снимков не найдено")
                else:
                    results.append("   • WebCite: недоступен")

        except Exception as e:
            results.append("   • WebCite: ошибка запроса")

        return results

    async def check_other_archives(self, url: str):
        """Проверка в других архивах"""
        results = []
        try:
            other_archives = [
                ("Library of Congress", f"https://www.loc.gov/websites/?q={url}"),
                ("UK Web Archive", f"https://www.webarchive.org.uk/wayback/archive/*/{url}"),
            ]

            for archive_name, archive_url in other_archives:
                try:
                    async with self.session.get(archive_url, timeout=8) as response:
                        if response.status == 200:
                            results.append(f"   • {archive_name}: возможны снимки")
                except:
                    continue

        except Exception as e:
            pass

        return results

    async def get_historical_snapshots(self, url: str, limit: int = 10):
        """Получение исторических снимков с датами"""
        results = []
        try:
            wayback_url = f"https://web.archive.org/cdx/search/cdx?url={url}&output=json&limit={limit}"

            async with self.session.get(wayback_url, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()

                    if len(data) > 1:
                        results.append(f"📅 *Исторические снимки ({len(data) - 1}):*")

                        for i, snapshot in enumerate(data[1:], 1):
                            if len(snapshot) >= 3:
                                timestamp = snapshot[1]
                                # Форматируем дату
                                date_str = f"{timestamp[:4]}-{timestamp[4:6]}-{timestamp[6:8]}"
                                time_str = f"{timestamp[8:10]}:{timestamp[10:12]}:{timestamp[12:14]}"

                                view_url = f"https://web.archive.org/web/{timestamp}/{snapshot[2]}"
                                results.append(f"   • {date_str} {time_str} - [просмотр]({view_url})")
                    else:
                        results.append("   • Исторические снимки не найдены")

        except Exception as e:
            results.append("   • Ошибка получения исторических снимков")

        return results

    async def search_deleted_content(self, keywords: str):
        """Поиск удаленного контента по ключевым словам"""
        results = []
        try:
            results.append(f"🔎 *Поиск удаленного контента:* `{keywords}`")

            search_patterns = [
                f"https://web.archive.org/web/*/{keywords}",
                f"https://archive.is/*/{keywords}",
            ]

            for pattern in search_patterns:
                try:
                    async with self.session.get(pattern, timeout=10) as response:
                        if response.status == 200:
                            results.append(f"   • Найдены совпадения в архивах")
                            break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка поиска удаленного контента: {e}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_archive_searcher = None


async def get_archive_searcher():
    global _archive_searcher
    if _archive_searcher is None:
        _archive_searcher = ArchiveSearchEngine()
    return _archive_searcher


async def search_archives(url: str):
    searcher = await get_archive_searcher()
    return await searcher.search_web_archives(url)


async def get_historical_data(url: str, limit: int = 10):
    searcher = await get_archive_searcher()
    return await searcher.get_historical_snapshots(url, limit)