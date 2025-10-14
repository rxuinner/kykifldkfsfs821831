import asyncio
import aiohttp
import logging
from bs4 import BeautifulSoup
import re


class UsernameSearchEngine:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

        # База сайтов для поиска (аналог Maigret)
        self.sites_database = {
            'GitHub': 'https://github.com/{}',
            'Twitter': 'https://twitter.com/{}',
            'Instagram': 'https://instagram.com/{}',
            'Reddit': 'https://reddit.com/user/{}',
            'VK': 'https://vk.com/{}',
            'Facebook': 'https://facebook.com/{}',
            'LinkedIn': 'https://linkedin.com/in/{}',
            'YouTube': 'https://youtube.com/{}',
            'Twitch': 'https://twitch.tv/{}',
            'Telegram': 'https://t.me/{}',
            'Pinterest': 'https://pinterest.com/{}',
            'Steam': 'https://steamcommunity.com/id/{}',
            'GitLab': 'https://gitlab.com/{}',
            'Keybase': 'https://keybase.io/{}',
            'HackerNews': 'https://news.ycombinator.com/user?id={}',
            'Dev.to': 'https://dev.to/{}',
            'Medium': 'https://medium.com/@{}',
            'Quora': 'https://quora.com/profile/{}',
            'Imgur': 'https://imgur.com/user/{}',
            'Spotify': 'https://open.spotify.com/user/{}',
            'SoundCloud': 'https://soundcloud.com/{}',
            'Last.fm': 'https://last.fm/user/{}',
            'Dribbble': 'https://dribbble.com/{}',
            'Behance': 'https://behance.net/{}',
            'Ebay': 'https://ebay.com/usr/{}',
            'Goodreads': 'https://goodreads.com/{}',
            'Bandcamp': 'https://bandcamp.com/{}',
            'Blogger': 'https://{}.blogspot.com',
            'WordPress': 'https://{}.wordpress.com',
            'About.me': 'https://about.me/{}',
            'Flipboard': 'https://flipboard.com/@{}',
            'Codepen': 'https://codepen.io/{}',
            'Pastebin': 'https://pastebin.com/u/{}',
            'Wikipedia': 'https://en.wikipedia.org/wiki/User:{}',
            'StackOverflow': 'https://stackoverflow.com/users/{}',
            'Academia': 'https://{}.academia.edu',
            'ResearchGate': 'https://researchgate.net/profile/{}',
            'SpeakerDeck': 'https://speakerdeck.com/{}',
            'SlideShare': 'https://slideshare.net/{}',
            'Udemy': 'https://udemy.com/user/{}',
            'Patreon': 'https://patreon.com/{}',
            'ProductHunt': 'https://producthunt.com/@{}',
            'AngelList': 'https://angel.co/{}',
            'Crunchbase': 'https://crunchbase.com/person/{}',
            'FreeCodeCamp': 'https://freecodecamp.org/{}',
            'LeetCode': 'https://leetcode.com/{}',
            'HackerRank': 'https://hackerrank.com/{}',
            'Codewars': 'https://codewars.com/users/{}',
            'Kaggle': 'https://kaggle.com/{}',
        }

    async def search_profiles(self, username: str):
        """Поиск профилей по username"""
        self.logger.info(f"Поиск профилей для: {username}")
        results = []

        # Ограничиваем количество одновременных запросов
        batch_size = 5

        sites_list = list(self.sites_database.items())

        for i in range(0, len(sites_list), batch_size):
            batch = sites_list[i:i + batch_size]
            tasks = []

            for site_name, url_pattern in batch:
                url = url_pattern.format(username)
                task = self.check_single_site(site_name, url, username)
                tasks.append(task)

            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in batch_results:
                if result and isinstance(result, str):
                    results.append(result)

            # Задержка между батчами чтобы не получить блокировку
            await asyncio.sleep(1)

        return results

    async def check_single_site(self, site_name: str, url: str, username: str):
        """Проверка одного сайта"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Connection': 'keep-alive',
            }

            async with self.session.get(url, headers=headers, timeout=10, allow_redirects=True, ssl=False) as response:
                if response.status == 200:
                    # Проверяем, что это не страница ошибки
                    content = await response.text()
                    if self.is_profile_page(content, username, site_name):
                        return f"🔍 {site_name}: {url}"

                elif response.status in [403, 429]:
                    return f"⚠️ {site_name}: Доступ ограничен (HTTP {response.status})"

        except asyncio.TimeoutError:
            return f"⏰ {site_name}: Таймаут"
        except Exception as e:
            # Пропускаем ошибки соединения
            pass

        return None

    def is_profile_page(self, html_content: str, username: str, site_name: str) -> bool:
        """Определяет, является ли страница профилем пользователя"""
        soup = BeautifulSoup(html_content, 'html.parser')

        # Удаляем скрипты и стили
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text().lower()

        # Признаки страницы ошибки
        error_indicators = [
            'page not found', 'not found', 'error', '404',
            'doesn\'t exist', 'does not exist', 'no longer exists',
            'user not found', 'profile not found', 'couldn\'t find',
            'this page is not available', 'sorry, this page',
            'the page you were looking for', 'page unavailable'
        ]

        for indicator in error_indicators:
            if indicator in text:
                return False

        # Признаки существующего профиля
        profile_indicators = [
            username.lower() in text,
            f'@{username}'.lower() in text,
            f'user: {username}'.lower() in text,
            f'profile: {username}'.lower() in text,
        ]

        # Проверяем title и meta-теги
        title = soup.find('title')
        if title:
            title_text = title.get_text().lower()
            if any(indicator in title_text for indicator in error_indicators):
                return False
            if username.lower() in title_text:
                return True

        # Проверяем meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            desc_text = meta_desc.get('content').lower()
            if username.lower() in desc_text:
                return True

        return any(profile_indicators)

    async def comprehensive_search(self, username: str):
        """Основная функция поиска (для совместимости с другими модулями)"""
        return await self.search_profiles(username)

    async def close(self):
        await self.session.close()


# Глобальные функции для импорта
_username_searcher = None


async def get_username_searcher():
    global _username_searcher
    if _username_searcher is None:
        _username_searcher = UsernameSearchEngine()
    return _username_searcher


async def comprehensive_search(username: str):
    searcher = await get_username_searcher()
    return await searcher.comprehensive_search(username)


async def search_profiles(username: str):
    searcher = await get_username_searcher()
    return await searcher.search_profiles(username)