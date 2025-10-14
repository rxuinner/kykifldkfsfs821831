import asyncio
import aiohttp
import json
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import re


class SocialMediaMonitor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()
        self.monitoring_data = {}
        self.load_monitoring_data()

    def load_monitoring_data(self):
        """Загрузка данных мониторинга из файла"""
        try:
            with open('data/social_monitoring.json', 'r', encoding='utf-8') as f:
                self.monitoring_data = json.load(f)
        except FileNotFoundError:
            self.monitoring_data = {}

    def save_monitoring_data(self):
        """Сохранение данных мониторинга"""
        with open('data/social_monitoring.json', 'w', encoding='utf-8') as f:
            json.dump(self.monitoring_data, f, ensure_ascii=False, indent=2)

    async def monitor_vk_profile(self, username: str):
        """Мониторинг изменений в профиле VK"""
        self.logger.info(f"Мониторинг VK профиля {username}")
        changes = []

        try:
            url = f"https://vk.com/{username}"
            async with self.session.get(url, timeout=15) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    # Извлечение основных данных профиля
                    current_data = {
                        'name': self.extract_vk_name(soup),
                        'status': self.extract_vk_status(soup),
                        'last_seen': self.extract_vk_last_seen(soup),
                        'friends_count': self.extract_vk_friends(soup),
                        'timestamp': datetime.now().isoformat()
                    }

                    # Сравнение с предыдущими данными
                    prev_data = self.monitoring_data.get(f"vk_{username}")
                    if prev_data:
                        changes = self.compare_profile_changes(prev_data, current_data, f"VK {username}")

                    # Сохранение текущих данных
                    self.monitoring_data[f"vk_{username}"] = current_data
                    self.save_monitoring_data()

        except Exception as e:
            self.logger.error(f"Ошибка мониторинга VK {username}: {e}")

        return changes

    async def monitor_telegram_channel(self, channel: str):
        """Мониторинг Telegram каналов через TGStat и аналоги"""
        self.logger.info(f"Мониторинг Telegram канала {channel}")
        changes = []

        try:
            # Используем открытые источники для мониторинга TG
            sources = [
                f"https://tgstat.com/search?q={channel}",
                f"https://t.me/s/{channel}",
            ]

            for source in sources:
                try:
                    async with self.session.get(source, timeout=10) as response:
                        if response.status == 200:
                            html = await response.text()

                            # Базовый анализ активности
                            if 'tgme_channel_info' in html or 'subscribers' in html.lower():
                                changes.append(f"📢 Активность в {channel} обнаружена")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка мониторинга TG {channel}: {e}")

        return changes

    async def monitor_instagram(self, username: str):
        """Мониторинг Instagram профиля"""
        self.logger.info(f"Мониторинг Instagram {username}")
        changes = []

        try:
            url = f"https://www.instagram.com/{username}/"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            async with self.session.get(url, headers=headers, timeout=15) as response:
                if response.status == 200:
                    html = await response.text()

                    # Поиск основных метрик
                    followers_match = re.search(r'(\d+[\d,]*)\s*followers', html)
                    posts_match = re.search(r'(\d+[\d,]*)\s*posts', html)

                    current_data = {
                        'followers': followers_match.group(1) if followers_match else 'N/A',
                        'posts': posts_match.group(1) if posts_match else 'N/A',
                        'timestamp': datetime.now().isoformat()
                    }

                    # Сравнение с предыдущими данными
                    prev_data = self.monitoring_data.get(f"ig_{username}")
                    if prev_data:
                        changes = self.compare_profile_changes(prev_data, current_data, f"Instagram {username}")

                    self.monitoring_data[f"ig_{username}"] = current_data
                    self.save_monitoring_data()

        except Exception as e:
            self.logger.error(f"Ошибка мониторинга Instagram {username}: {e}")

        return changes

    def extract_vk_name(self, soup):
        """Извлечение имени из VK профиля"""
        try:
            title = soup.find('title')
            if title:
                return title.text.split('|')[0].strip()
        except:
            pass
        return "N/A"

    def extract_vk_status(self, soup):
        """Извлечение статуса VK"""
        try:
            status_elem = soup.find('div', class_='profile_status')
            if status_elem:
                return status_elem.text.strip()
        except:
            pass
        return "N/A"

    def extract_vk_last_seen(self, soup):
        """Извлечение времени последнего визита VK"""
        try:
            seen_elem = soup.find('span', class_='pp_last_activity_text')
            if seen_elem:
                return seen_elem.text.strip()
        except:
            pass
        return "N/A"

    def extract_vk_friends(self, soup):
        """Извлечение количества друзей VK"""
        try:
            friends_elem = soup.find('a', href=re.compile(r'/friends'))
            if friends_elem:
                count_text = friends_elem.text
                numbers = re.findall(r'\d+', count_text)
                return numbers[0] if numbers else "N/A"
        except:
            pass
        return "N/A"

    def compare_profile_changes(self, old_data, new_data, profile_name):
        """Сравнение изменений в профиле"""
        changes = []

        for key in new_data:
            if key in old_data and old_data[key] != new_data[key] and key != 'timestamp':
                changes.append(f"🔄 {profile_name}: {key} изменилось с '{old_data[key]}' на '{new_data[key]}'")

        return changes

    async def comprehensive_social_monitoring(self, username: str):
        """Комплексный мониторинг всех социальных сетей"""
        self.logger.info(f"Комплексный мониторинг для {username}")

        tasks = [
            self.monitor_vk_profile(username),
            self.monitor_instagram(username),
            self.monitor_telegram_channel(username),
        ]

        # Параллельный мониторинг
        all_changes = await asyncio.gather(*tasks)

        # Объединяем все изменения
        combined_changes = []
        for change_list in all_changes:
            combined_changes.extend(change_list)

        return combined_changes if combined_changes else [f"✅ Изменений в профилях {username} не обнаружено"]

    async def close(self):
        await self.session.close()


# Глобальные функции для использования в боте
_social_monitor = None


async def get_social_monitor():
    global _social_monitor
    if _social_monitor is None:
        _social_monitor = SocialMediaMonitor()
    return _social_monitor


async def monitor_social_media(username: str):
    monitor = await get_social_monitor()
    return await monitor.comprehensive_social_monitoring(username)