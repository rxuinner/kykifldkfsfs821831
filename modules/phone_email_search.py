import asyncio
import aiohttp
import re
import logging
from phonenumbers import parse, is_valid_number, format_number, PhoneNumberFormat
import dns.resolver


class PhoneEmailSearchEngine:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

    async def phone_number_search(self, phone_number: str):
        """Комплексный поиск по номеру телефона"""
        self.logger.info(f"Поиск по номеру телефона: {phone_number}")
        results = []

        try:
            # Валидация и форматирование номера
            parsed_number = self.validate_phone_number(phone_number)
            if not parsed_number:
                return ["❌ Неверный формат номера телефона"]

            formatted_number = format_number(parsed_number, PhoneNumberFormat.E164)
            international_number = format_number(parsed_number, PhoneNumberFormat.INTERNATIONAL)

            results.append(f"📞 Анализ номера: {international_number}")

            # Проверка через различные сервисы
            tasks = [
                self.check_telegram_by_phone(formatted_number),
                self.check_whatsapp_by_phone(formatted_number),
                self.check_vk_by_phone(formatted_number),
                self.check_open_source_phone_dbs(formatted_number),
            ]

            phone_results = await asyncio.gather(*tasks)
            for result_list in phone_results:
                results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка поиска по телефону: {e}")
            results.append(f"❌ Ошибка обработки номера: {str(e)}")

        return results if len(results) > 1 else ["❌ Информация по номеру не найдена"]

    async def email_search(self, email: str):
        """Комплексный поиск по email адресу"""
        self.logger.info(f"Поиск по email: {email}")
        results = []

        try:
            if not self.validate_email(email):
                return ["❌ Неверный формат email адреса"]

            results.append(f"📧 Анализ email: {email}")

            # Множественные проверки
            tasks = [
                self.check_gravatar(email),
                self.check_social_media_by_email(email),
                self.check_breaches_by_email(email),
                self.check_domain_info(email.split('@')[1]),
            ]

            email_results = await asyncio.gather(*tasks)
            for result_list in email_results:
                results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка поиска по email: {e}")
            results.append(f"❌ Ошибка обработки email: {str(e)}")

        return results if len(results) > 1 else ["❌ Информация по email не найдена"]

    def validate_phone_number(self, phone_number: str):
        """Валидация номера телефона"""
        try:
            parsed = parse(phone_number, None)
            return parsed if is_valid_number(parsed) else None
        except:
            return None

    def validate_email(self, email: str):
        """Валидация email адреса"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    async def check_telegram_by_phone(self, phone: str):
        """Проверка привязки номера к Telegram"""
        results = []
        try:
            # Используем открытые методы проверки
            tg_urls = [
                f"https://t.me/+{phone}",
                f"https://api.telegram.org/bot{phone}/getMe",  # Это пример, нужны реальные методы
            ]

            for url in tg_urls:
                try:
                    async with self.session.get(url, timeout=10) as response:
                        if response.status in [200, 302]:
                            results.append(f"✈️ Найден в Telegram")
                            break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка проверки Telegram: {e}")

        return results

    async def check_whatsapp_by_phone(self, phone: str):
        """Проверка привязки номера к WhatsApp"""
        results = []
        try:
            # Используем публичные методы проверки
            wa_url = f"https://wa.me/{phone}"
            async with self.session.get(wa_url, timeout=10, allow_redirects=True) as response:
                if response.status == 200:
                    final_url = str(response.url)
                    if 'message' not in final_url.lower():
                        results.append("💚 Найден в WhatsApp")

        except Exception as e:
            self.logger.error(f"Ошибка проверки WhatsApp: {e}")

        return results

    async def check_vk_by_phone(self, phone: str):
        """Проверка привязки номера к VK"""
        results = []
        try:
            # Косвенные методы проверки через VK
            vk_urls = [
                f"https://vk.com/phone/{phone}",
                f"https://vk.com/search?c%5Bphone%5D={phone}",
            ]

            for url in vk_urls:
                try:
                    async with self.session.get(url, timeout=10) as response:
                        if response.status == 200:
                            text = await response.text()
                            if 'profile' in text or 'user' in text:
                                results.append("🔵 Возможная привязка к VK")
                                break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка проверки VK: {e}")

        return results

    async def check_gravatar(self, email: str):
        """Проверка Gravatar по email"""
        results = []
        try:
            import hashlib
            email_hash = hashlib.md5(email.lower().encode()).hexdigest()
            gravatar_url = f"https://www.gravatar.com/avatar/{email_hash}?d=404"

            async with self.session.get(gravatar_url, timeout=10) as response:
                if response.status == 200:
                    results.append("🖼️ Найден Gravatar профиль")

        except Exception as e:
            self.logger.error(f"Ошибка проверки Gravatar: {e}")

        return results

    async def check_social_media_by_email(self, email: str):
        """Проверка социальных сетей по email"""
        results = []
        try:
            # Используем Holehe-подобные методы
            social_sites = {
                'Facebook': f'https://facebook.com/search/people/?q={email}',
                'Twitter': f'https://twitter.com/search?q={email}',
                'GitHub': f'https://github.com/search?q={email}&type=users',
            }

            for site, url in social_sites.items():
                try:
                    async with self.session.get(url, timeout=10) as response:
                        if response.status == 200:
                            text = await response.text()
                            if 'user' in text.lower() or 'profile' in text.lower():
                                results.append(f"👤 Упоминание на {site}")
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка проверки соцсетей по email: {e}")

        return results

    async def check_breaches_by_email(self, email: str):
        """Проверка утечек по email (интеграция с модулем утечек)"""
        from modules.leak_search import search_leaks

        try:
            leak_results = await search_leaks(email)
            return [f"🚨 {result}" for result in leak_results if "✅" not in result]
        except Exception as e:
            self.logger.error(f"Ошибка проверки утечек: {e}")
            return []

    async def check_domain_info(self, domain: str):
        """Анализ домена email"""
        results = []
        try:
            # Проверка MX записей
            try:
                mx_records = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: dns.resolver.resolve(domain, 'MX')
                )
                if mx_records:
                    results.append(f"🌐 Домен активен (MX: {len(mx_records)} записей)")
            except:
                results.append("🌐 Домен неактивен или не существует")

        except Exception as e:
            self.logger.error(f"Ошибка проверки домена: {e}")

        return results

    async def check_open_source_phone_dbs(self, phone: str):
        """Проверка по открытым базам номеров"""
        results = []
        try:
            # Примеры открытых источников
            open_sources = [
                f"https://numverify.com/{phone}",
                f"https://truecaller.com/search/{phone}",
            ]

            for source in open_sources:
                try:
                    async with self.session.get(source, timeout=8) as response:
                        if response.status == 200:
                            results.append(f"📋 Упоминание в открытых базах")
                            break
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка проверки открытых БД: {e}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_phone_email_engine = None


async def get_phone_email_engine():
    global _phone_email_engine
    if _phone_email_engine is None:
        _phone_email_engine = PhoneEmailSearchEngine()
    return _phone_email_engine


async def search_phone(phone_number: str):
    engine = await get_phone_email_engine()
    return await engine.phone_number_search(phone_number)


async def search_email(email: str):
    engine = await get_phone_email_engine()
    return await engine.email_search(email)