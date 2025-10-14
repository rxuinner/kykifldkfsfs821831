import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from modules import social_media, leak_search, phone_email_search, domain_ip_search, visual_analysis, archive_search, document_analysis, geolocation
from modules.username_search import comprehensive_search


class OSINTSuperBot:
    def __init__(self, token: str):
        """Инициализация бота со всеми модулями."""
        self.application = Application.builder().token(token).build()
        self.logger = logging.getLogger(__name__)
        self.setup_handlers()

    # В класс OSINTSuperBot добавляем новые методы:

    async def admin_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда для получения статистики бота (только для администраторов)"""
        # Проверка прав администратора
        if not await self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Недостаточно прав.")
            return

        try:
            from core.cache_manager import get_cache_manager
            from core.performance_optimizer import get_performance_optimizer
            from core.error_handler import get_error_handler

            cache_manager = await get_cache_manager()
            performance_optimizer = await get_performance_optimizer()
            error_handler = await get_error_handler()

            # Сбор статистики
            cache_stats = await cache_manager.get_cache_stats()
            performance_stats = performance_optimizer.get_performance_stats()
            system_stats = performance_optimizer.get_system_stats()
            error_stats = error_handler.get_error_statistics()

            stats_message = [
                "📊 *Статистика OSINT Бота*",
                "",
                "💾 *Кэш:*",
                f"• Всего записей: `{cache_stats.get('total_entries', 0)}`",
                f"• Действительных: `{cache_stats.get('valid_entries', 0)}`",
                f"• Всего обращений: `{cache_stats.get('total_accesses', 0)}`",
                "",
                "⚡ *Производительность:*",
                f"• Всего запросов: `{performance_stats.get('total_requests', 0)}`",
                f"• Успешных: `{performance_stats.get('successful_requests', 0)}`",
                f"• Успешность: `{performance_stats.get('success_rate', 0) * 100:.1f}%`",
                f"• Ср. время ответа: `{performance_stats.get('avg_response_time', 0):.2f}с`",
                "",
                "🖥️ *Система:*",
                f"• Память: `{system_stats.get('memory_usage_mb', 0):.1f} MB`",
                f"• CPU: `{system_stats.get('system_cpu_percent', 0):.1f}%`",
                f"• Потоки: `{system_stats.get('threads_count', 0)}`",
                "",
                "🛡️ *Ошибки:*",
                f"• Всего ошибок: `{error_stats.get('total_errors', 0)}`",
            ]

            # Добавляем статистику по типам ошибок
            for error_type, count in list(error_stats.get('error_types', {}).items())[:5]:
                stats_message.append(f"• {error_type}: `{count}`")

            await update.message.reply_text("\n".join(stats_message), parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка получения статистики: {str(e)}")

    async def admin_cleanup(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда очистки кэша и старых данных"""
        if not await self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Недостаточно прав.")
            return

        try:
            from core.cache_manager import get_cache_manager
            from core.error_handler import get_error_handler

            cache_manager = await get_cache_manager()
            error_handler = await get_error_handler()

            # Очистка кэша
            await cache_manager.cleanup_expired_cache()

            # Очистка старых ошибок
            await error_handler.cleanup_old_errors(days=7)

            await update.message.reply_text("✅ Очистка выполнена успешно")

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка очистки: {str(e)}")

    async def phone_search_stub(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📞 Модуль поиска по телефону временно отключен")

    async def email_search_stub(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📧 Модуль поиска по email временно отключен")

    async def domain_search_stub(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🌐 Модуль анализа доменов временно отключен")

    async def ip_search_stub(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📡 Модуль анализа IP временно отключен")

    async def social_monitor_stub(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📊 Модуль мониторинга соцсетей временно отключен")

    async def admin_export(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Экспорт данных бота"""
        if not await self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Недостаточно прав.")
            return

        try:
            from core.cache_manager import get_cache_manager
            import datetime

            cache_manager = await get_cache_manager()

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            export_path = f"data/export/cache_export_{timestamp}.json"

            success = await cache_manager.export_cache_data(export_path)

            if success:
                with open(export_path, 'rb') as export_file:
                    await update.message.reply_document(
                        document=export_file,
                        filename=f"osint_bot_export_{timestamp}.json",
                        caption="📤 Экспорт данных бота"
                    )
            else:
                await update.message.reply_text("❌ Ошибка экспорта данных")

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка экспорта: {str(e)}")

    async def is_admin(self, user_id: int) -> bool:
        """Проверка прав администратора"""
        # Список ID администраторов (заменить на реальные ID)
        admin_ids = [873287622]  # Пример ID
        return user_id in admin_ids

    # Обновляем setup_handlers для административных команд
    def setup_handlers(self):
        """Регистрация обработчиков команд"""
        command_handlers = [
            CommandHandler("start", self.start),
            CommandHandler("search", self.full_search),
            CommandHandler("username", self.username_search),
            CommandHandler("leak", self.leak_search),
            CommandHandler("phone", self.phone_search),
            CommandHandler("email", self.email_search),
            CommandHandler("domain", self.domain_search),
            CommandHandler("ip", self.ip_search),
            CommandHandler("image", self.image_analysis),
            CommandHandler("archive", self.archive_search),
            CommandHandler("document", self.document_analysis),
            CommandHandler("geo", self.geolocation_analysis),
            CommandHandler("social", self.social_monitor_stub),  # Заглушка
            CommandHandler("help", self.show_help),
        ]

        # Административные команды (только для админов)
        admin_commands = [
            CommandHandler("stats", self.admin_stats, filters.User(user_id=[873287622])),
            CommandHandler("cleanup", self.admin_cleanup, filters.User(user_id=[873287622])),
            CommandHandler("export", self.admin_export, filters.User(user_id=[873287622])),
        ]

        for handler in command_handlers + admin_commands:
            self.application.add_handler(handler)

    async def image_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды анализа изображения"""
        if not context.args:
            await update.message.reply_text("❌ Укажите URL изображения для анализа.")
            return

        image_url = ' '.join(context.args)
        await update.message.reply_text(f"🖼️ *Анализ изображения:* `{image_url}`", parse_mode='Markdown')

        try:
            results = await visual_analysis.analyze_image(image_url)
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")

    async def archive_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды поиска в архивах"""
        if not context.args:
            await update.message.reply_text("❌ Укажите URL для поиска в архивах.")
            return

        url = ' '.join(context.args)
        await update.message.reply_text(f"📚 *Поиск в архивах:* `{url}`", parse_mode='Markdown')

        try:
            results = await archive_search.search_archives(url)
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка поиска: {str(e)}")

    async def document_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды анализа документа"""
        if not context.args:
            await update.message.reply_text("❌ Укажите URL документа для анализа.")
            return

        doc_url = ' '.join(context.args)
        await update.message.reply_text(f"📄 *Анализ документа:* `{doc_url}`", parse_mode='Markdown')

        try:
            results = await document_analysis.analyze_document(doc_url)
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")

    async def geolocation_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды геолокационного анализа"""
        if not context.args:
            await update.message.reply_text("❌ Укажите координаты (lat,lon) или адрес для анализа.")
            return

        query = ' '.join(context.args)

        # Определяем тип запроса (координаты или адрес)
        if ',' in query and len(query.split(',')) == 2:
            try:
                lat, lon = map(float, query.split(','))
                await update.message.reply_text(f"📍 *Анализ координат:* `{lat}, {lon}`", parse_mode='Markdown')
                results = await geolocation.analyze_coordinates(lat, lon)
            except ValueError:
                await update.message.reply_text("❌ Неверный формат координат. Используйте: lat,lon")
                return
        else:
            await update.message.reply_text(f"🏠 *Анализ адреса:* `{query}`", parse_mode='Markdown')
            results = await geolocation.analyze_address(query)

        try:
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")

    # Обновляем setup_handlers для новых команд:
    def setup_handlers(self):
        """Регистрация обработчиков команд"""
        command_handlers = [
            CommandHandler("start", self.start),
            CommandHandler("search", self.full_search),
            CommandHandler("username", self.username_search),
            CommandHandler("leak", self.leak_search),
            CommandHandler("phone", self.phone_search),
            CommandHandler("email", self.email_search),
            CommandHandler("domain", self.domain_search),
            CommandHandler("ip", self.ip_search),
            CommandHandler("social", self.social_monitor),
            CommandHandler("report", self.generate_report),
            CommandHandler("image", self.image_analysis),
            CommandHandler("archive", self.archive_search),
            CommandHandler("document", self.document_analysis),
            CommandHandler("geo", self.geolocation_analysis),
            CommandHandler("help", self.show_help),
        ]

        for handler in command_handlers:
            self.application.add_handler(handler)

    # В класс OSINTSuperBot добавляем новые методы:

    async def domain_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды анализа домена"""
        if not context.args:
            await update.message.reply_text("❌ Укажите домен для анализа.")
            return

        domain = ' '.join(context.args)
        await update.message.reply_text(f"🌐 *Анализ домена:* `{domain}`", parse_mode='Markdown')

        try:
            results = await domain_ip_search.analyze_domain(domain)
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")

    async def ip_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды анализа IP-адреса"""
        if not context.args:
            await update.message.reply_text("❌ Укажите IP-адрес для анализа.")
            return

        ip = ' '.join(context.args)
        await update.message.reply_text(f"📡 *Анализ IP-адреса:* `{ip}`", parse_mode='Markdown')

        try:
            results = await domain_ip_search.analyze_ip(ip)
            response = "\n".join(results)

            if len(response) > 4096:
                for x in range(0, len(response), 4096):
                    await update.message.reply_text(response[x:x + 4096], parse_mode='Markdown')
            else:
                await update.message.reply_text(response, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка анализа: {str(e)}")

    async def generate_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Генерация полного отчета"""
        if not context.args:
            await update.message.reply_text("❌ Укажите username для генерации отчета.")
            return

        username = ' '.join(context.args)
        await update.message.reply_text(f"📊 *Генерация отчета для:* `{username}`", parse_mode='Markdown')

        try:
            # Собираем данные из всех модулей
            search_data = {
                'username': username,
                'social_media': await social_media.monitor_social_media(username),
                'leaks': await leak_search.search_leaks(username),
                'emails': [],  # Заглушка - нужно реализовать сбор
                'phones': [],  # Заглушка - нужно реализовать сбор
            }

            # Генерируем отчет
            report_path = await visualizer.generate_osint_report(search_data)

            if report_path:
                with open(report_path, 'rb') as report_file:
                    await update.message.reply_document(
                        document=report_file,
                        filename=f"{username}_osint_report.txt",
                        caption=f"📄 OSINT отчет для {username}"
                    )
            else:
                await update.message.reply_text("❌ Ошибка генерации отчета")

        except Exception as e:
            await update.message.reply_text(f"❌ Ошибка генерации отчета: {str(e)}")

    # Обновляем setup_handlers для новых команд:
    def setup_handlers(self):
        """Регистрация обработчиков команд"""
        command_handlers = [
            CommandHandler("start", self.start),
            CommandHandler("search", self.full_search),
            CommandHandler("username", self.username_search),
            CommandHandler("leak", self.leak_search),
            CommandHandler("phone", self.phone_search),
            CommandHandler("email", self.email_search),
            CommandHandler("domain", self.domain_search),
            CommandHandler("ip", self.ip_search),
            CommandHandler("social", self.social_monitor),
            CommandHandler("report", self.generate_report),
            CommandHandler("help", self.show_help),
        ]

        for handler in command_handlers:
            self.application.add_handler(handler)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Приветственное сообщение и краткая инструкция."""
        welcome_text = """
🔍 *OSINT Super Bot Activated* 🔍

*Доступные команды:*
🕵️ `/search <никнейм>` - _Полный поиск по всем источникам_
👤 `/username <никнейм>` - _Поиск профилей по никнейму_
📚 `/leak <данные>` - _Поиск в утечках (email/телефон)_ 
📞 `/phone <номер>` - _Поиск по номеру телефона_
📧 `/email <адрес>` - _Поиск по email адресу_
🌐 `/domain <домен>` - _Анализ домена и IP_
📊 `/social <никнейм>` - _Мониторинг соцсетей и Telegram_

*Пример:* `/search john_doe`
        """
        await update.message.reply_text(welcome_text, parse_mode='Markdown')

    async def full_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Комплексный поиск по всем модулям."""
        if not context.args:
            await update.message.reply_text("❌ Укажите запрос для поиска. Например: `/search john_doe`",
                                            parse_mode='Markdown')
            return

        query = ' '.join(context.args)
        await update.message.reply_text(f"🔍 *Запуск полного поиска по запросу:* `{query}`", parse_mode='Markdown')

        # Сбор результатов от всех модулей (будет реализовано)
        results = []

        # Поиск по никнейму
        # Поиск по никнейму
        username_results = await comprehensive_search(query)
        if username_results:
            results.append("👤 *Найдены профили:*\n" + "\n".join(username_results))

        # Поиск в утечках
        leak_results = await leak_search.search_leaks(query)
        if leak_results:
            results.append("📚 *Данные в утечках:*\n" + "\n".join(leak_results))

        # Формируем итоговый отчет
        final_report = "\n\n".join(results) if results else "❌ По данному запросу ничего не найдено."

        # Разбиваем длинное сообщение на части (из-за ограничений Telegram)
        if len(final_report) > 4096:
            for x in range(0, len(final_report), 4096):
                await update.message.reply_text(final_report[x:x + 4096], parse_mode='Markdown')
        else:
            await update.message.reply_text(final_report, parse_mode='Markdown')

    # Заглушки для обработчиков команд (будут подробно расписаны в следующих частях)
    async def username_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("❌ Укажите никнейм для поиска.")
            return
        username = ' '.join(context.args)
        await update.message.reply_text(f"🔍 *Запуск поиска профилей для:* `{username}`", parse_mode='Markdown')
        results = await comprehensive_search(username)  # ИЗМЕНИТЬ ЭТУ СТРОКУ
        response = "\n".join(results) if results else "❌ Профили не найдены."
        await update.message.reply_text(response, parse_mode='Markdown')

    async def leak_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⚙️ *Модуль поиска в утечках активирован...*", parse_mode='Markdown')

    async def phone_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⚙️ *Модуль поиска по номеру телефона активирован...*", parse_mode='Markdown')

    async def email_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⚙️ *Модуль поиска по email активирован...*", parse_mode='Markdown')

    async def domain_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⚙️ *Модуль анализа доменов активирован...*", parse_mode='Markdown')

    async def social_monitor(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("⚙️ *Модуль мониторинга соцсетей активирован...*", parse_mode='Markdown')

    async def show_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = """
📖 *Руководство по использованию OSINT Super Bot*

*Основные команды:*
• `/start` - Запуск бота и краткое описание
• `/help` - Это подробное руководство

*Команды поиска:*
• `/username <никнейм>` - Поиск аккаунтов по имени пользователя
• `/leak <email/телефон>` - Проверка наличия в утечках данных
• `/phone <номер>` - Поиск информации по номеру телефона
• `/email <адрес>` - Поиск информации по email адресу
• `/domain <домен>` - Анализ домена, IP и связанных ресурсов
• `/social <никнейм>` - Мониторинг активности в социальных сетях

*Комплексный поиск:*
• `/search <запрос>` - Запускает все доступные проверки одновременно

*Примеры использования:*
1. Поиск всех профилей человека: `/search ivanov_ivan`
2. Проверка email на утечки: `/leak example@mail.com`
3. Анализ сайта компании: `/domain company.com`
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')

    def run(self):
        """Запуск бота."""
        self.logger.info("OSINT Super Bot запущен...")
        self.application.run_polling()


if __name__ == "__main__":
    bot = OSINTSuperBot("8075570294:AAFqh6QM-VrcM554nzid83r1lHYG_y5d8es")
    bot.run()