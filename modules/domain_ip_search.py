import asyncio
import aiohttp
import whois
import socket
import dns.resolver
import logging
from urllib.parse import urlparse
import json


class DomainIPAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.cache_manager = None
        self.performance_optimizer = None
        self.error_handler = None

    async def initialize(self):
        self.cache_manager = await get_cache_manager()
        self.performance_optimizer = await get_performance_optimizer()
        self.error_handler = await get_error_handler()

    async def comprehensive_domain_analysis(self, domain: str):
        if self.cache_manager is None:
            await self.initialize()

        # Проверка кэша
        cached_result = await self.cache_manager.get_cached_data(domain, "domain_analysis")
        if cached_result:
            return cached_result

        try:
            clean_domain = self.clean_domain(domain)
            results = [f"🌐 *Комплексный анализ домена:* `{clean_domain}`"]

            # Параллельный анализ с оптимизацией
            tasks = [
                self.whois_analysis(clean_domain),
                self.dns_analysis(clean_domain),
                self.ssl_certificate_analysis(clean_domain),
                self.subdomain_enumeration(clean_domain),
            ]

            analysis_results = await self.performance_optimizer.rate_limited_gather(
                tasks, category='domain_analysis', delay=0.1
            )

            for result_list in analysis_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

            # Кэширование результатов
            await self.cache_manager.set_cached_data(domain, "domain_analysis", results, ttl_hours=12)
            await self.cache_manager.log_search_history(domain, "domain_analysis", len(results))

            return results

        except Exception as e:
            error_info = await self.error_handler.handle_async_error(e, {
                'domain': domain,
                'module': 'domain_analysis'
            })
            return [f"❌ Ошибка анализа домена: {error_info['error_id']}"]

    async def comprehensive_domain_analysis(self, domain: str):
        """Комплексный анализ домена: WHOIS, DNS, SSL, связанные ресурсы"""
        self.logger.info(f"Запуск анализа домена: {domain}")
        results = []

        try:
            # Очистка домена от протокола
            clean_domain = self.clean_domain(domain)
            results.append(f"🌐 *Комплексный анализ домена:* `{clean_domain}`")

            # Параллельный запуск всех проверок
            tasks = [
                self.whois_analysis(clean_domain),
                self.dns_analysis(clean_domain),
                self.ssl_certificate_analysis(clean_domain),
                self.subdomain_enumeration(clean_domain),
                self.website_technologies_analysis(clean_domain),
                self.check_security_services(clean_domain)
            ]

            analysis_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result_list in analysis_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка анализа домена: {e}")
            results.append(f"❌ Ошибка анализа: {str(e)}")

        return results if len(results) > 1 else ["❌ Информация по домену не найдена"]

    async def ip_address_analysis(self, ip: str):
        """Анализ IP-адреса: геолокация, провайдер, связанные домены"""
        self.logger.info(f"Анализ IP-адреса: {ip}")
        results = []

        try:
            results.append(f"📡 *Анализ IP-адреса:* `{ip}`")

            tasks = [
                self.ip_geolocation(ip),
                self.ip_whois(ip),
                self.reverse_dns_lookup(ip),
                self.check_ip_reputation(ip)
            ]

            ip_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result_list in ip_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка анализа IP: {e}")
            results.append(f"❌ Ошибка анализа IP: {str(e)}")

        return results

    async def whois_analysis(self, domain: str):
        """Детальный WHOIS анализ"""
        results = []
        try:
            w = await asyncio.get_event_loop().run_in_executor(
                None, lambda: whois.whois(domain)
            )

            if w:
                results.append("📄 *WHOIS информация:*")
                if w.creation_date:
                    created = w.creation_date[0] if isinstance(w.creation_date, list) else w.creation_date
                    results.append(f"   • Создан: `{created}`")
                if w.expiration_date:
                    expires = w.expiration_date[0] if isinstance(w.expiration_date, list) else w.expiration_date
                    results.append(f"   • Истекает: `{expires}`")
                if w.registrar:
                    results.append(f"   • Регистратор: `{w.registrar}`")
                if w.name_servers:
                    ns_list = list(w.name_servers)[:3]
                    results.append(f"   • NS-серверы: `{', '.join(ns_list)}`")

        except Exception as e:
            results.append(f"   • WHOIS: ошибка получения данных")

        return results

    async def dns_analysis(self, domain: str):
        """Полный DNS анализ"""
        results = []
        try:
            results.append("🔍 *DNS записи:*")

            # Проверка основных типов записей
            record_types = ['A', 'AAAA', 'MX', 'TXT', 'NS', 'CNAME']

            for record_type in record_types:
                try:
                    answers = await asyncio.get_event_loop().run_in_executor(
                        None, lambda rt=record_type: dns.resolver.resolve(domain, rt)
                    )
                    if answers:
                        values = [str(rdata) for rdata in answers][:3]  # Ограничим вывод
                        results.append(f"   • {record_type}: `{', '.join(values)}`")
                except:
                    continue

        except Exception as e:
            results.append(f"   • DNS: ошибка анализа")

        return results

    async def ssl_certificate_analysis(self, domain: str):
        """Анализ SSL сертификата"""
        results = []
        try:
            import ssl
            import datetime

            context = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()

                    if cert:
                        results.append("🔐 *SSL сертификат:*")

                        # Срок действия
                        if 'notAfter' in cert:
                            expires = datetime.datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
                            days_left = (expires - datetime.datetime.now()).days
                            results.append(f"   • Действителен еще: `{days_left}` дней")

                        # Издатель
                        if 'issuer' in cert:
                            issuer = dict(x[0] for x in cert['issuer'])
                            org = issuer.get('organizationName', 'Unknown')
                            results.append(f"   • Издатель: `{org}`")

        except Exception as e:
            results.append("   • SSL: анализ недоступен")

        return results

    async def subdomain_enumeration(self, domain: str):
        """Поиск поддоменов через открытые источники"""
        results = []
        try:
            # Используем публичные источники для поиска поддоменов
            subdomain_sources = [
                f"https://crt.sh/?q=%.{domain}&output=json",
                f"https://api.hackertarget.com/hostsearch/?q={domain}",
            ]

            found_subdomains = set()

            for source in subdomain_sources:
                try:
                    async with self.session.get(source, timeout=10) as response:
                        if response.status == 200:
                            data = await response.text()
                            # Простой парсинг поддоменов
                            import re
                            domains_found = re.findall(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', data)
                            for found_domain in domains_found:
                                if domain in found_domain and found_domain != domain:
                                    found_subdomains.add(found_domain)
                except:
                    continue

            if found_subdomains:
                results.append("🎯 *Найдены поддомены:*")
                for subdomain in list(found_subdomains)[:5]:  # Ограничим вывод
                    results.append(f"   • `{subdomain}`")

        except Exception as e:
            self.logger.error(f"Ошибка поиска поддоменов: {e}")

        return results

    async def website_technologies_analysis(self, domain: str):
        """Анализ технологий веб-сайта"""
        results = []
        try:
            url = f"https://{domain}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            async with self.session.get(url, headers=headers, timeout=15, ssl=False) as response:
                if response.status == 200:
                    html = await response.text()
                    results.append("🛠 *Технологии сайта:*")

                    # Анализ заголовков и мета-тегов
                    server = response.headers.get('Server', 'N/A')
                    if server != 'N/A':
                        results.append(f"   • Сервер: `{server}`")

                    # Поиск признаков CMS и фреймворков
                    technologies = []
                    if 'wp-content' in html:
                        technologies.append('WordPress')
                    if 'static/bundle' in html:
                        technologies.append('React')
                    if '/bitrix/' in html:
                        technologies.append('Bitrix')
                    if 'jquery' in html.lower():
                        technologies.append('jQuery')

                    if technologies:
                        results.append(f"   • Технологии: `{', '.join(technologies)}`")

        except Exception as e:
            results.append("   • Технологии: анализ недоступен")

        return results

    async def check_security_services(self, domain: str):
        """Проверка через сервисы безопасности"""
        results = []
        try:
            security_checks = [
                ("VirusTotal", f"https://www.virustotal.com/api/v3/domains/{domain}"),
                ("URLScan", f"https://urlscan.io/api/v1/search/?q={domain}"),
            ]

            for service_name, api_url in security_checks:
                try:
                    async with self.session.get(api_url, timeout=10) as response:
                        if response.status == 200:
                            results.append(f"   • {service_name}: данные доступны")
                except:
                    continue

        except Exception as e:
            pass

        return results

    async def ip_geolocation(self, ip: str):
        """Геолокация IP-адреса"""
        results = []
        try:
            url = f"http://ip-api.com/json/{ip}"
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if data['status'] == 'success':
                        results.append("📍 *Геолокация IP:*")
                        results.append(f"   • Страна: `{data.get('country', 'N/A')}`")
                        results.append(f"   • Город: `{data.get('city', 'N/A')}`")
                        results.append(f"   • Провайдер: `{data.get('isp', 'N/A')}`")

        except Exception as e:
            results.append("   • Геолокация: сервис недоступен")

        return results

    async def ip_whois(self, ip: str):
        """WHOIS информация для IP"""
        results = []
        try:
            # Используем whois для IP
            w = await asyncio.get_event_loop().run_in_executor(
                None, lambda: whois.whois(ip)
            )

            if w and w.network:
                results.append("📋 *IP WHOIS:*")
                if w.network.name:
                    results.append(f"   • Сеть: `{w.network.name}`")
                if w.network.cidr:
                    results.append(f"   • CIDR: `{w.network.cidr}`")

        except Exception as e:
            results.append("   • IP WHOIS: данные недоступны")

        return results

    async def reverse_dns_lookup(self, ip: str):
        """Обратный DNS поиск"""
        results = []
        try:
            hostname = await asyncio.get_event_loop().run_in_executor(
                None, lambda: socket.gethostbyaddr(ip)[0]
            )
            results.append(f"   • Обратный DNS: `{hostname}`")
        except:
            results.append("   • Обратный DNS: не найден")

        return results

    async def check_ip_reputation(self, ip: str):
        """Проверка репутации IP"""
        results = []
        try:
            # Простая проверка через AbuseIPDB
            url = f"https://api.abuseipdb.com/api/v2/check?ipAddress={ip}"
            headers = {'Key': 'd29c4401fc44a45aef76174d2e635d4bc19429d2e719993d3e978818adeee800e2bb86c40a76eb61'}  # Требуется API ключ

            async with self.session.get(url, headers=headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    score = data['data'].get('abuseConfidenceScore', 0)
                    results.append(f"   • Репутация: `{score}%` (0% = чисто)")
                else:
                    results.append("   • Репутация: сервис недоступен")
        except:
            results.append("   • Репутация: проверка недоступна")

        return results

    def clean_domain(self, domain: str):
        """Очистка домена от протокола и пути"""
        if domain.startswith(('http://', 'https://')):
            parsed = urlparse(domain)
            return parsed.netloc
        return domain

    async def close(self):
        await self.session.close()


# Глобальные функции
_domain_analyzer = None


async def get_domain_analyzer():
    global _domain_analyzer
    if _domain_analyzer is None:
        _domain_analyzer = DomainIPAnalyzer()
    return _domain_analyzer


async def analyze_domain(domain: str):
    analyzer = await get_domain_analyzer()
    return await analyzer.comprehensive_domain_analysis(domain)


async def analyze_ip(ip: str):
    analyzer = await get_domain_analyzer()
    return await analyzer.ip_address_analysis(ip)