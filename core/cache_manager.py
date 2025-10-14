import json
import pickle
import hashlib
import logging
from datetime import datetime, timedelta
import sqlite3
import asyncio
from pathlib import Path
import gzip
import aiofiles


class CacheManager:
    def __init__(self, cache_dir: str = "data/cache"):
        self.logger = logging.getLogger(__name__)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.cache_dir / "osint_cache.db"
        self.init_database()

    def init_database(self):
        """Инициализация базы данных для кэша"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    data BLOB,
                    created_at TIMESTAMP,
                    expires_at TIMESTAMP,
                    query_type TEXT,
                    access_count INTEGER DEFAULT 0
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT,
                    query_type TEXT,
                    results_count INTEGER,
                    created_at TIMESTAMP,
                    user_id TEXT
                )
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_expires_at ON cache(expires_at)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_query_type ON cache(query_type)
            ''')

            conn.commit()
            conn.close()

        except Exception as e:
            self.logger.error(f"Ошибка инициализации БД: {e}")

    def generate_cache_key(self, query: str, query_type: str) -> str:
        """Генерация уникального ключа для кэша"""
        key_string = f"{query_type}:{query}".lower().strip()
        return hashlib.md5(key_string.encode()).hexdigest()

    async def get_cached_data(self, query: str, query_type: str, max_age_hours: int = 24):
        """Получение данных из кэша"""
        try:
            cache_key = self.generate_cache_key(query, query_type)

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT data, created_at FROM cache 
                WHERE key = ? AND expires_at > ?
            ''', (cache_key, datetime.now()))

            result = cursor.fetchone()

            if result:
                data, created_at = result
                # Обновляем счетчик обращений
                cursor.execute('''
                    UPDATE cache SET access_count = access_count + 1 
                    WHERE key = ?
                ''', (cache_key,))
                conn.commit()

                # Декомпрессия данных
                decompressed_data = gzip.decompress(data)
                cached_result = pickle.loads(decompressed_data)

                self.logger.info(f"Кэш попадание для {query_type}: {query}")
                conn.close()
                return cached_result

            conn.close()
            return None

        except Exception as e:
            self.logger.error(f"Ошибка получения из кэша: {e}")
            return None

    async def set_cached_data(self, query: str, query_type: str, data, ttl_hours: int = 24):
        """Сохранение данных в кэш"""
        try:
            cache_key = self.generate_cache_key(query, query_type)
            created_at = datetime.now()
            expires_at = created_at + timedelta(hours=ttl_hours)

            # Компрессия данных
            serialized_data = pickle.dumps(data)
            compressed_data = gzip.compress(serialized_data)

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR REPLACE INTO cache 
                (key, data, created_at, expires_at, query_type, access_count)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (cache_key, compressed_data, created_at, expires_at, query_type, 0))

            conn.commit()
            conn.close()

            self.logger.info(f"Данные сохранены в кэш: {query_type}: {query}")

        except Exception as e:
            self.logger.error(f"Ошибка сохранения в кэш: {e}")

    async def log_search_history(self, query: str, query_type: str, results_count: int, user_id: str = "unknown"):
        """Логирование истории поиска"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO search_history 
                (query, query_type, results_count, created_at, user_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (query, query_type, results_count, datetime.now(), user_id))

            conn.commit()
            conn.close()

        except Exception as e:
            self.logger.error(f"Ошибка логирования истории: {e}")

    async def cleanup_expired_cache(self):
        """Очистка просроченного кэша"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('DELETE FROM cache WHERE expires_at < ?', (datetime.now(),))
            deleted_count = cursor.rowcount

            conn.commit()
            conn.close()

            self.logger.info(f"Очищено {deleted_count} просроченных записей кэша")

        except Exception as e:
            self.logger.error(f"Ошибка очистки кэша: {e}")

    async def get_cache_stats(self):
        """Получение статистики кэша"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('SELECT COUNT(*) FROM cache')
            total_entries = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM cache WHERE expires_at > ?', (datetime.now(),))
            valid_entries = cursor.fetchone()[0]

            cursor.execute('SELECT SUM(access_count) FROM cache')
            total_accesses = cursor.fetchone()[0] or 0

            cursor.execute('''
                SELECT query_type, COUNT(*) 
                FROM cache 
                GROUP BY query_type
            ''')
            type_stats = cursor.fetchall()

            conn.close()

            return {
                'total_entries': total_entries,
                'valid_entries': valid_entries,
                'total_accesses': total_accesses,
                'type_stats': dict(type_stats)
            }

        except Exception as e:
            self.logger.error(f"Ошибка получения статистики: {e}")
            return {}

    async def export_cache_data(self, output_path: str):
        """Экспорт данных кэша"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT key, query_type, created_at, access_count 
                FROM cache 
                WHERE expires_at > ?
            ''', (datetime.now(),))

            cache_data = cursor.fetchall()

            export_info = {
                'export_time': datetime.now().isoformat(),
                'total_entries': len(cache_data),
                'entries': []
            }

            for entry in cache_data:
                export_info['entries'].append({
                    'key': entry[0],
                    'query_type': entry[1],
                    'created_at': entry[2],
                    'access_count': entry[3]
                })

            async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(export_info, indent=2, ensure_ascii=False))

            conn.close()
            return True

        except Exception as e:
            self.logger.error(f"Ошибка экспорта кэша: {e}")
            return False


# Глобальный экземпляр менеджера кэша
_cache_manager = None


async def get_cache_manager():
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager