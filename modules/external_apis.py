import aiohttp
import logging
from typing import Dict, List, Optional


class ExternalAPIManager:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

    async def search_with_maigret(self, username: str) -> List[str]:
        """Интеграция с Maigret для поиска по никнеймам"""
        self.logger.info(f"Maigret поиск для {username}")
        results = []

        try:
            # Используем публичное API Maigret или локальный запуск
            maigret_urls = [
                f"https://maigret.herokuapp.com/api/check?username={username}",
                # Можно добавить другие инстансы
            ]

            for url in maigret_urls:
                try:
                    async with self.session.get(url, timeout=30) as response:
                        if response.status == 200:
                            data = await response.json()
                            if data.get('sites'):
                                for site_info in data['sites'][:10]:  # Ограничим вывод
                                    if site_info.get('exists'):
                                        results.append(f"• {site_info['name']}: {site_info.get('url', '')}")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка Maigret API: {e}")

        return results

    async def check_haveibeenpwned(self, email: str) -> List[str]:
        """Проверка утечек через Have I Been Pwned API"""
        self.logger.info(f"HIBP проверка для {email}")
        results = []

        try:
            url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}"
            headers = {
                'User-Agent': 'OSINT-Super-Bot-v1.0',
                'hibp-api-key': ''  # Можно получить бесплатный ключ
            }

            async with self.session.get(url, headers=headers, timeout=15) as response:
                if response.status == 200:
                    breaches = await response.json()
                    for breach in breaches[:5]:
                        results.append(f"🚨 {breach['Name']} ({breach['BreachDate']})")
                elif response.status == 404:
                    results.append("✅ Email не найден в известных утечках")
                else:
                    results.append(f"⚠️ HIBP API: {response.status}")

        except Exception as e:
            self.logger.error(f"Ошибка HIBP API: {e}")

        return results

    async def search_with_intelx(self, query: str) -> List[str]:
        """Поиск через IntelligenceX (альтернатива)"""
        self.logger.info(f"IntelligenceX поиск для {query}")
        results = []

        try:
            # Используем публичные возможности IntelligenceX
            intelx_urls = [
                f"https://public.intelx.io/search?q={query}",
            ]

            for url in intelx_urls:
                try:
                    async with self.session.get(url, timeout=15) as response:
                        if response.status == 200:
                            text = await response.text()
                            if 'search-result' in text.lower():
                                results.append("🔍 Найдены совпадения в IntelligenceX")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка IntelligenceX: {e}")

        return results

    async def check_virustotal_domain(self, domain: str) -> List[str]:
        """Проверка домена через VirusTotal API"""
        self.logger.info(f"VirusTotal проверка домена {domain}")
        results = []

        try:
            url = f"https://www.virustotal.com/api/v3/domains/{domain}"
            headers = {
                'x-apikey': '972e7ea4eb73c5826f1e50a8ae07e36c36357f045958221864d2eec82831fa2a'  # Требуется API ключ
            }

            async with self.session.get(url, headers=headers, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()
                    stats = data['data']['attributes']['last_analysis_stats']
                    results.append(f"🛡️ VirusTotal: {stats['malicious']} вредоносных / {stats['total']} всего")
                else:
                    results.append("🛡️ VirusTotal: данные недоступны")

        except Exception as e:
            self.logger.error(f"Ошибка VirusTotal: {e}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_api_manager = None


async def get_api_manager():
    global _api_manager
    if _api_manager is None:
        _api_manager = ExternalAPIManager()
    return _api_manager


async def search_external_apis(username: str, email: str = None, domain: str = None):
    """Комплексный поиск через все внешние API"""
    manager = await get_api_manager()
    results = []

    # Поиск по никнейму
    if username:
        maigret_results = await manager.search_with_maigret(username)
        results.extend(maigret_results)

        intelx_results = await manager.search_with_intelx(username)
        results.extend(intelx_results)

    # Поиск по email
    if email:
        hibp_results = await manager.check_haveibeenpwned(email)
        results.extend(hibp_results)

    # Проверка домена
    if domain:
        vt_results = await manager.check_virustotal_domain(domain)
        results.extend(vt_results)

    return results