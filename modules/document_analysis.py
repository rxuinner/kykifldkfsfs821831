import asyncio
import aiohttp
import logging
import os
from urllib.parse import urlparse
import hashlib


class DocumentAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = aiohttp.ClientSession()

    async def analyze_document_url(self, doc_url: str):
        """Анализ документа по URL"""
        self.logger.info(f"Анализ документа: {doc_url}")
        results = []

        try:
            results.append(f"📄 *Анализ документа:* `{doc_url}`")

            # Определяем тип документа
            file_type = self.get_file_type(doc_url)
            results.append(f"   • Тип файла: `{file_type}`")

            # Загрузка документа
            doc_data = await self.download_document(doc_url)
            if not doc_data:
                return ["❌ Не удалось загрузить документ"]

            # Анализ в зависимости от типа файла
            if file_type in ['pdf', 'doc', 'docx']:
                metadata_results = await self.extract_document_metadata(doc_data, file_type)
                results.extend(metadata_results)

            # Общий анализ
            general_results = await self.general_document_analysis(doc_data, doc_url)
            results.extend(general_results)

        except Exception as e:
            self.logger.error(f"Ошибка анализа документа: {e}")
            results.append(f"❌ Ошибка анализа: {str(e)}")

        return results

    def get_file_type(self, url: str):
        """Определение типа файла по URL"""
        try:
            parsed = urlparse(url)
            path = parsed.path.lower()

            if path.endswith('.pdf'):
                return 'pdf'
            elif path.endswith('.doc'):
                return 'doc'
            elif path.endswith('.docx'):
                return 'docx'
            elif path.endswith('.xls') or path.endswith('.xlsx'):
                return 'excel'
            elif path.endswith('.ppt') or path.endswith('.pptx'):
                return 'powerpoint'
            elif path.endswith('.txt'):
                return 'text'
            else:
                return 'unknown'
        except:
            return 'unknown'

    async def download_document(self, url: str):
        """Загрузка документа"""
        try:
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    return await response.read()
        except Exception as e:
            self.logger.error(f"Ошибка загрузки документа: {e}")
        return None

    async def extract_document_metadata(self, doc_data: bytes, file_type: str):
        """Извлечение метаданных документа"""
        results = []
        try:
            results.append("📊 *Метаданные документа:*")

            if file_type == 'pdf':
                pdf_results = await self.analyze_pdf_metadata(doc_data)
                results.extend(pdf_results)
            elif file_type in ['doc', 'docx']:
                word_results = await self.analyze_word_metadata(doc_data, file_type)
                results.extend(word_results)

        except Exception as e:
            results.append("   • Метаданные: ошибка извлечения")

        return results

    async def analyze_pdf_metadata(self, pdf_data: bytes):
        """Анализ PDF метаданных"""
        results = []
        try:
            # Базовый анализ PDF без специализированных библиотек
            pdf_text = pdf_data.decode('latin-1', errors='ignore')

            # Поиск основных метаданных в PDF
            metadata_patterns = {
                'Title': '/Title',
                'Author': '/Author',
                'Subject': '/Subject',
                'Keywords': '/Keywords',
                'Creator': '/Creator',
                'Producer': '/Producer',
                'CreationDate': '/CreationDate',
                'ModDate': '/ModDate',
            }

            found_metadata = False
            for field_name, pattern in metadata_patterns.items():
                if pattern in pdf_text:
                    # Упрощенное извлечение значения
                    start_idx = pdf_text.find(pattern) + len(pattern)
                    end_idx = pdf_text.find('>>', start_idx)
                    if end_idx != -1:
                        value = pdf_text[start_idx:end_idx].strip()
                        if value and len(value) < 100:  # Ограничим длину
                            results.append(f"   • {field_name}: `{value}`")
                            found_metadata = True

            if not found_metadata:
                results.append("   • Метаданные PDF: не найдены или скрыты")

        except Exception as e:
            results.append("   • PDF анализ: ошибка")

        return results

    async def analyze_word_metadata(self, doc_data: bytes, file_type: str):
        """Анализ метаданных Word документов"""
        results = []
        try:
            # Базовый анализ без специализированных библиотек
            doc_text = doc_data.decode('latin-1', errors='ignore')

            # Поиск признаков метаданных в бинарных данных
            metadata_indicators = [
                ('Author', 'Author'),
                ('Title', 'Title'),
                ('Subject', 'Subject'),
                ('Keywords', 'Keywords'),
                ('Comments', 'Comments'),
                ('Template', 'Template'),
                ('Last Author', 'Last Author'),
                ('Revision Number', 'Revision Number'),
                ('Application', 'Application'),
                ('Company', 'Company'),
            ]

            found_metadata = False
            for field_name, indicator in metadata_indicators:
                if indicator.encode() in doc_data:
                    results.append(f"   • {field_name}: присутствует в метаданных")
                    found_metadata = True

            if not found_metadata:
                results.append("   • Метаданные Word: не найдены")

        except Exception as e:
            results.append("   • Word анализ: ошибка")

        return results

    async def general_document_analysis(self, doc_data: bytes, doc_url: str):
        """Общий анализ документа"""
        results = []
        try:
            results.append("🔍 *Общий анализ:*")

            # Размер файла
            file_size = len(doc_data)
            results.append(f"   • Размер файла: `{file_size} байт`")

            # Хэш файла для идентификации
            file_hash = hashlib.md5(doc_data).hexdigest()
            results.append(f"   • MD5 хэш: `{file_hash}`")

            # Проверка на потенциально опасные паттерны
            if self.check_suspicious_patterns(doc_data):
                results.append("   • ⚠️ Обнаружены подозрительные паттерны")
            else:
                results.append("   • Подозрительные паттерны: не обнаружены")

        except Exception as e:
            results.append("   • Общий анализ: ошибка")

        return results

    def check_suspicious_patterns(self, data: bytes):
        """Проверка на подозрительные паттерны в файле"""
        suspicious_indicators = [
            b'JavaScript',
            b'VBScript',
            b'PowerShell',
            b'cmd.exe',
            b'powershell',
            b'Scripting.FileSystemObject',
        ]

        for indicator in suspicious_indicators:
            if indicator in data:
                return True
        return False

    async def search_document_references(self, filename: str):
        """Поиск ссылок на документ в интернете"""
        results = []
        try:
            results.append(f"🔎 *Поиск ссылок на документ:* `{filename}`")

            search_queries = [
                f'"{filename}" filetype:pdf',
                f'"{filename}" document',
                f'inurl:"{filename}"',
            ]

            for query in search_queries:
                search_url = f"https://www.google.com/search?q={query}"
                results.append(f"   • [Поиск: {query}]({search_url})")

        except Exception as e:
            self.logger.error(f"Ошибка поиска ссылок: {e}")

        return results

    async def close(self):
        await self.session.close()


# Глобальные функции
_document_analyzer = None


async def get_document_analyzer():
    global _document_analyzer
    if _document_analyzer is None:
        _document_analyzer = DocumentAnalyzer()
    return _document_analyzer


async def analyze_document(doc_url: str):
    analyzer = await get_document_analyzer()
    return await analyzer.analyze_document_url(doc_url)