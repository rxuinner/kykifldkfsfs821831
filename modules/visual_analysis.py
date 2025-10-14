import asyncio
import aiohttp
import logging
from PIL import Image, ExifTags
import io
import json
from urllib.parse import urlencode
import hashlib
import os


class VisualAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()
        self.output_dir = "data/images"
        os.makedirs(self.output_dir, exist_ok=True)

    async def analyze_image_url(self, image_url: str):
        """Комплексный анализ изображения по URL"""
        self.logger.info(f"Анализ изображения: {image_url}")
        results = []

        try:
            results.append(f"🖼️ *Анализ изображения:* `{image_url}`")

            # Загрузка изображения
            image_data = await self.download_image(image_url)
            if not image_data:
                return ["❌ Не удалось загрузить изображение"]

            # Параллельный анализ
            tasks = [
                self.extract_exif_data(image_data),
                self.reverse_image_search(image_url),
                self.analyze_image_metadata(image_data),
                self.check_image_forensics(image_data),
            ]

            analysis_results = await asyncio.gather(*tasks, return_exceptions=True)

            for result_list in analysis_results:
                if isinstance(result_list, list):
                    results.extend(result_list)

        except Exception as e:
            self.logger.error(f"Ошибка анализа изображения: {e}")
            results.append(f"❌ Ошибка анализа: {str(e)}")

        return results

    async def download_image(self, url: str):
        """Загрузка изображения"""
        try:
            async with self.session.get(url, timeout=15) as response:
                if response.status == 200:
                    return await response.read()
        except Exception as e:
            self.logger.error(f"Ошибка загрузки изображения: {e}")
        return None

    async def extract_exif_data(self, image_data: bytes):
        """Извлечение EXIF метаданных"""
        results = []
        try:
            image = Image.open(io.BytesIO(image_data))
            exif_data = image._getexif()

            if exif_data:
                results.append("📊 *EXIF метаданные:*")

                # Основные теги EXIF
                exif_tags = {
                    271: 'Производитель камеры',
                    272: 'Модель камеры',
                    306: 'Дата и время',
                    36867: 'Дата съемки',
                    36868: 'Дата оцифровки',
                    33434: 'Выдержка',
                    33437: 'Диафрагма',
                    34855: 'ISO',
                    37378: 'Фокусное расстояние',
                    37383: 'Вспышка',
                    37385: 'Фокусное расстояние (35mm)',
                    274: 'Ориентация',
                    282: 'Разрешение X',
                    283: 'Разрешение Y',
                    296: 'Единицы разрешения',
                    531: 'YCbCr Positioning',
                    41728: 'Режим съемки',
                    41729: 'Источник белого',
                    41985: 'Режим замера',
                    41986: 'Тип источника',
                    41987: 'Режим сцены',
                    41990: 'Контраст',
                    41991: 'Насыщенность',
                    41992: 'Резкость',
                    41993: 'Настройки устройства',
                    41994: 'Расстояние до объекта'
                }

                found_data = False
                for tag_id, value in exif_data.items():
                    tag_name = ExifTags.TAGS.get(tag_id, tag_id)
                    human_name = exif_tags.get(tag_id, tag_name)

                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='ignore')
                        except:
                            value = str(value)

                    if tag_id in exif_tags and value:
                        results.append(f"   • {human_name}: `{value}`")
                        found_data = True

                if not found_data:
                    results.append("   • EXIF данные отсутствуют или скрыты")
            else:
                results.append("   • EXIF данные не найдены")

        except Exception as e:
            results.append("   • EXIF: ошибка извлечения")

        return results

    async def reverse_image_search(self, image_url: str):
        """Обратный поиск по изображению через различные сервисы"""
        results = []
        try:
            results.append("🔍 *Обратный поиск изображения:*")

            search_engines = [
                ("Google Images", f"https://www.google.com/searchbyimage?image_url={image_url}"),
                ("Yandex Images", f"https://yandex.ru/images/search?url={image_url}&rpt=imageview"),
                ("TinEye", f"https://www.tineye.com/search?url={image_url}"),
                ("Bing Visual Search", f"https://www.bing.com/images/search?q=imgurl:{image_url}"),
            ]

            for engine_name, search_url in search_engines:
                try:
                    async with self.session.get(search_url, timeout=10, allow_redirects=True) as response:
                        if response.status == 200:
                            results.append(f"   • {engine_name}: [ссылка]({search_url})")
                except:
                    continue

        except Exception as e:
            self.logger.error(f"Ошибка обратного поиска: {e}")

        return results

    async def analyze_image_metadata(self, image_data: bytes):
        """Анализ базовых метаданных изображения"""
        results = []
        try:
            image = Image.open(io.BytesIO(image_data))

            results.append("📐 *Характеристики изображения:*")
            results.append(f"   • Формат: `{image.format}`")
            results.append(f"   • Размер: `{image.size[0]}x{image.size[1]} пикселей`")
            results.append(f"   • Режим: `{image.mode}`")

            # Анализ цветового профиля
            if hasattr(image, 'info'):
                if 'icc_profile' in image.info:
                    results.append("   • Цветовой профиль: присутствует")
                else:
                    results.append("   • Цветовой профиль: отсутствует")

        except Exception as e:
            results.append("   • Метаданные: ошибка анализа")

        return results

    async def check_image_forensics(self, image_data: bytes):
        """Базовая проверка на манипуляции с изображением"""
        results = []
        try:
            results.append("🔎 *Форензика изображения:*")

            # Проверка ошибок уровня JPEG
            try:
                image = Image.open(io.BytesIO(image_data))
                image.verify()  # Проверка целостности
                results.append("   • Целостность: изображение не повреждено")
            except:
                results.append("   • Целостность: возможное повреждение")

            # Проверка размера и соотношения сторон
            image = Image.open(io.BytesIO(image_data))
            width, height = image.size
            aspect_ratio = width / height

            if 0.7 <= aspect_ratio <= 1.4:
                results.append("   • Соотношение сторон: стандартное")
            else:
                results.append("   • Соотношение сторон: нестандартное")

            # Проверка размера файла
            file_size = len(image_data)
            if file_size < 100000:  # 100KB
                results.append("   • Размер файла: очень маленький")
            elif file_size > 5000000:  # 5MB
                results.append("   • Размер файла: очень большой")
            else:
                results.append("   • Размер файла: нормальный")

        except Exception as e:
            results.append("   • Форензика: ошибка анализа")

        return results

    async def analyze_multiple_images(self, image_urls: list):
        """Анализ нескольких изображений"""
        results = []
        try:
            results.append(f"🖼️ *Анализ {len(image_urls)} изображений:*")

            tasks = [self.analyze_image_url(url) for url in image_urls[:5]]  # Ограничим
            all_results = await asyncio.gather(*tasks)

            for i, image_results in enumerate(all_results):
                if image_results and len(image_results) > 1:
                    results.append(f"\n📸 *Изображение {i + 1}:*")
                    results.extend(image_results[1:])  # Пропускаем заголовок

        except Exception as e:
            self.logger.error(f"Ошибка анализа нескольких изображений: {e}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_visual_analyzer = None


async def get_visual_analyzer():
    global _visual_analyzer
    if _visual_analyzer is None:
        _visual_analyzer = VisualAnalyzer()
    return _visual_analyzer


async def analyze_image(image_url: str):
    analyzer = await get_visual_analyzer()
    return await analyzer.analyze_image_url(image_url)


async def analyze_images(image_urls: list):
    analyzer = await get_visual_analyzer()
    return await analyzer.analyze_multiple_images(image_urls)