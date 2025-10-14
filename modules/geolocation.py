import asyncio
import aiohttp
import logging
import json


class GeolocationAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

    async def analyze_coordinates(self, lat: float, lon: float):
        """Анализ географических координат"""
        self.logger.info(f"Анализ координат: {lat}, {lon}")
        results = []

        try:
            results.append(f"📍 *Анализ координат:* `{lat}, {lon}`")

            tasks = [
                self.reverse_geocoding(lat, lon),
                self.get_location_info(lat, lon),
                self.get_satellite_imagery(lat, lon),
                self.check_nearby_places(lat, lon),
            ]

            geo_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result_list in geo_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка анализа координат: {e}")
            results.append(f"❌ Ошибка анализа: {str(e)}")

        return results

    async def reverse_geocoding(self, lat: float, lon: float):
        """Обратное геокодирование (координаты -> адрес)"""
        results = []
        try:
            services = [
                (f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json", "OpenStreetMap"),
                (f"https://api.opencagedata.com/geocode/v1/json?q={lat}+{lon}&key=3cb6d41f13cd4577b71a82891f67523f", "OpenCage"),
            ]

            for service_url, service_name in services:
                try:
                    async with self.session.get(service_url, timeout=10) as response:
                        if response.status == 200:
                            data = await response.json()
                            address = self.extract_address(data, service_name)
                            if address:
                                results.append(f"   • {service_name}: `{address}`")
                                break
                except:
                    continue

        except Exception as e:
            results.append("   • Геокодирование: ошибка")

        return results

    def extract_address(self, data: dict, service: str):
        """Извлечение адреса из ответа сервиса"""
        try:
            if service == "OpenStreetMap":
                return data.get('display_name', 'Адрес не найден')
            elif service == "OpenCage":
                if 'results' in data and data['results']:
                    return data['results'][0].get('formatted', 'Адрес не найден')
            return "Адрес не найден"
        except:
            return "Ошибка извлечения адреса"

    async def get_location_info(self, lat: float, lon: float):
        """Получение информации о местоположении"""
        results = []
        try:
            results.append("🏞️ *Информация о местоположении:*")

            # Часовой пояс
            timezone_url = f"http://api.timezonedb.com/v2.1/get-time-zone?key=IHGBFPO7GKGM&format=json&by=position&lat={lat}&lng={lon}"

            try:
                async with self.session.get(timezone_url, timeout=8) as response:
                    if response.status == 200:
                        tz_data = await response.json()
                        timezone = tz_data.get('zoneName', 'Неизвестно')
                        results.append(f"   • Часовой пояс: `{timezone}`")
            except:
                results.append("   • Часовой пояс: недоступен")

            # Высота над уровнем моря
            elevation_url = f"https://api.open-elevation.com/api/v1/lookup?locations={lat},{lon}"

            try:
                async with self.session.get(elevation_url, timeout=8) as response:
                    if response.status == 200:
                        elev_data = await response.json()
                        if 'results' in elev_data and elev_data['results']:
                            elevation = elev_data['results'][0].get('elevation', 'Неизвестно')
                            results.append(f"   • Высота: `{elevation} м`")
            except:
                results.append("   • Высота: недоступна")

        except Exception as e:
            results.append("   • Информация о местоположении: ошибка")

        return results

    async def get_satellite_imagery(self, lat: float, lon: float):
        """Получение ссылок на спутниковые снимки"""
        results = []
        try:
            results.append("🛰️ *Спутниковые снимки:*")

            map_services = [
                (f"https://www.google.com/maps/@{lat},{lon},15z", "Google Maps"),
                (f"https://yandex.ru/maps/?pt={lon},{lat}&z=15", "Yandex Maps"),
                (f"https://www.openstreetmap.org/#map=15/{lat}/{lon}", "OpenStreetMap"),
                (f"https://www.bing.com/maps?cp={lat}~{lon}&lvl=15", "Bing Maps"),
            ]

            for map_url, service_name in map_services:
                results.append(f"   • {service_name}: [открыть]({map_url})")

        except Exception as e:
            results.append("   • Спутниковые снимки: ошибка")

        return results

    async def check_nearby_places(self, lat: float, lon: float):
        """Поиск nearby мест и достопримечательностей"""
        results = []
        try:
            results.append("🏢 *Ближайшие объекты:*")

            # Используем OpenStreetMap для поиска nearby объектов
            osm_url = f"https://overpass-api.de/api/interpreter?data=[out:json];(node(around:1000,{lat},{lon})[~'^(amenity|shop|tourism)$'~'.'];);out;"

            try:
                async with self.session.get(osm_url, timeout=10) as response:
                    if response.status == 200:
                        osm_data = await response.json()
                        places = self.extract_nearby_places(osm_data)
                        if places:
                            for place in places[:5]:  # Ограничим вывод
                                results.append(f"   • {place}")
                        else:
                            results.append("   • Ближайшие объекты не найдены")
            except:
                results.append("   • Ближайшие объекты: сервис недоступен")

        except Exception as e:
            results.append("   • Ближайшие объекты: ошибка")

        return results

    def extract_nearby_places(self, osm_data: dict):
        """Извлечение nearby мест из данных OSM"""
        places = []
        try:
            if 'elements' in osm_data:
                for element in osm_data['elements']:
                    if 'tags' in element:
                        tags = element['tags']
                        name = tags.get('name', 'Безымянный объект')
                        amenity = tags.get('amenity', '')
                        shop = tags.get('shop', '')
                        tourism = tags.get('tourism', '')

                        place_type = amenity or shop or tourism or 'объект'
                        places.append(f"{name} ({place_type})")

        except:
            pass

        return places[:10]  # Ограничим количество

    async def analyze_address(self, address: str):
        """Анализ адреса (прямое геокодирование)"""
        results = []
        try:
            results.append(f"🏠 *Анализ адреса:* `{address}`")

            geocoding_url = f"https://nominatim.openstreetmap.org/search?q={address}&format=json"

            async with self.session.get(geocoding_url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if data:
                        first_result = data[0]
                        lat = first_result.get('lat')
                        lon = first_result.get('lon')
                        display_name = first_result.get('display_name', 'Неизвестно')

                        results.append(f"   • Координаты: `{lat}, {lon}`")
                        results.append(f"   • Полный адрес: `{display_name}`")

                        # Дополнительный анализ по координатам
                        coord_results = await self.analyze_coordinates(float(lat), float(lon))
                        results.extend(coord_results[1:])  # Пропускаем заголовок
                    else:
                        results.append("   • Адрес не найден")
                else:
                    results.append("   • Сервис геокодирования недоступен")

        except Exception as e:
            self.logger.error(f"Ошибка анализа адреса: {e}")
            results.append(f"❌ Ошибка анализа: {str(e)}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_geolocation_analyzer = None


async def get_geolocation_analyzer():
    global _geolocation_analyzer
    if _geolocation_analyzer is None:
        _geolocation_analyzer = GeolocationAnalyzer()
    return _geolocation_analyzer


async def analyze_coordinates(lat: float, lon: float):
    analyzer = await get_geolocation_analyzer()
    return await analyzer.analyze_coordinates(lat, lon)


async def analyze_address(address: str):
    analyzer = await get_geolocation_analyzer()
    return await analyzer.analyze_address(address)