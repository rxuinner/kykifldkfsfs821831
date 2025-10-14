import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
from datetime import datetime
import json
import logging
from PIL import Image, ImageDraw, ImageFont
import io
import os


class OSINTVisualizer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.output_dir = "data/reports"
        os.makedirs(self.output_dir, exist_ok=True)

    async def create_relationship_graph(self, username: str, connections_data: dict):
        """Создание графа связей на основе найденных данных"""
        self.logger.info(f"Создание графа связей для {username}")

        try:
            G = nx.Graph()

            # Добавляем центральный узел - целевого пользователя
            G.add_node(username, type='target', size=3000)

            # Добавляем социальные сети как связанные узлы
            if 'social_media' in connections_data:
                for platform, profile_url in connections_data['social_media'].items():
                    platform_node = f"{platform}"
                    G.add_node(platform_node, type='platform', size=1500)
                    G.add_edge(username, platform_node, weight=2)

            # Добавляем связанные email адреса
            if 'emails' in connections_data:
                for email in connections_data['emails'][:5]:  # Ограничим количество
                    email_node = f"Email\\n{email[:10]}..."
                    G.add_node(email_node, type='email', size=1200)
                    G.add_edge(username, email_node, weight=1.5)

            # Добавляем телефоны
            if 'phones' in connections_data:
                for phone in connections_data['phones'][:3]:
                    phone_node = f"Phone\\n{phone[-4:]}"
                    G.add_node(phone_node, type='phone', size=1200)
                    G.add_edge(username, phone_node, weight=1.5)

            # Создаем визуализацию
            plt.figure(figsize=(16, 12))
            pos = nx.spring_layout(G, k=3, iterations=50)

            # Разные цвета для разных типов узлов
            node_colors = []
            for node in G.nodes():
                node_type = G.nodes[node].get('type', 'other')
                colors = {'target': '#FF6B6B', 'platform': '#4ECDC4',
                          'email': '#45B7D1', 'phone': '#96CEB4', 'other': '#FECA57'}
                node_colors.append(colors.get(node_type, '#FECA57'))

            # Рисуем граф
            nx.draw_networkx_nodes(G, pos, node_size=[G.nodes[node].get('size', 800)
                                                      for node in G.nodes()],
                                   node_color=node_colors, alpha=0.9)
            nx.draw_networkx_edges(G, pos, width=2, alpha=0.6, edge_color='gray')
            nx.draw_networkx_labels(G, pos, font_size=8, font_family='sans-serif')

            plt.title(f"Граф связей: {username}", fontsize=16, pad=20)
            plt.axis('off')

            # Сохраняем график
            graph_path = f"{self.output_dir}/{username}_graph.png"
            plt.savefig(graph_path, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()

            return graph_path

        except Exception as e:
            self.logger.error(f"Ошибка создания графа: {e}")
            return None

    async def generate_comprehensive_report(self, search_data: dict):
        """Генерация комплексного отчета в текстовом формате"""
        self.logger.info("Генерация комплексного отчета")

        try:
            username = search_data.get('username', 'Unknown')
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            report_lines = [
                "=" * 60,
                f"OSINT ОТЧЕТ: {username}",
                f"Сгенерирован: {timestamp}",
                "=" * 60,
                ""
            ]

            # Социальные сети
            if search_data.get('social_media'):
                report_lines.extend([
                    "СОЦИАЛЬНЫЕ СЕТИ:",
                    "-" * 40
                ])
                for platform, url in search_data['social_media'].items():
                    report_lines.append(f"• {platform}: {url}")
                report_lines.append("")

            # Email адреса
            if search_data.get('emails'):
                report_lines.extend([
                    "EMAIL АДРЕСА:",
                    "-" * 40
                ])
                for email in search_data['emails']:
                    report_lines.append(f"• {email}")
                report_lines.append("")

            # Телефоны
            if search_data.get('phones'):
                report_lines.extend([
                    "ТЕЛЕФОННЫЕ НОМЕРА:",
                    "-" * 40
                ])
                for phone in search_data['phones']:
                    report_lines.append(f"• {phone}")
                report_lines.append("")

            # Утечки данных
            if search_data.get('leaks'):
                report_lines.extend([
                    "УТЕЧКИ ДАННЫХ:",
                    "-" * 40
                ])
                for leak in search_data['leaks']:
                    report_lines.append(f"• {leak}")
                report_lines.append("")

            # Домены и IP
            if search_data.get('domains'):
                report_lines.extend([
                    "ДОМЕНЫ И IP:",
                    "-" * 40
                ])
                for domain_info in search_data['domains']:
                    report_lines.append(f"• {domain_info}")
                report_lines.append("")

            # Сохраняем отчет
            report_path = f"{self.output_dir}/{username}_report.txt"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(report_lines))

            return report_path

        except Exception as e:
            self.logger.error(f"Ошибка генерации отчета: {e}")
            return None

    async def create_digital_footprint_map(self, username: str, footprint_data: dict):
        """Создание карты цифрового следа"""
        self.logger.info(f"Создание карты цифрового следа для {username}")

        try:
            # Создаем изображение для визуализации
            img = Image.new('RGB', (1200, 800), color='white')
            draw = ImageDraw.Draw(img)

            # Заголовок
            title = f"Карта цифрового следа: {username}"
            draw.text((50, 30), title, fill='black')

            # Время генерации
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            draw.text((50, 60), f"Сгенерировано: {timestamp}", fill='gray')

            # Размещаем элементы на карте
            y_position = 120
            sections = [
                ('Социальные сети', footprint_data.get('social_media', {})),
                ('Email адреса', {email: '' for email in footprint_data.get('emails', [])}),
                ('Телефоны', {phone: '' for phone in footprint_data.get('phones', [])}),
                ('Утечки', {leak: '' for leak in footprint_data.get('leaks', [])}),
            ]

            for section_name, items in sections:
                if items:
                    draw.text((50, y_position), f"▸ {section_name}:", fill='darkblue')
                    y_position += 30

                    for item_name, item_value in list(items.items())[:8]:  # Ограничим вывод
                        draw.text((80, y_position), f"• {item_name}", fill='black')
                        y_position += 25

                    y_position += 15

            # Сохраняем изображение
            map_path = f"{self.output_dir}/{username}_footprint.png"
            img.save(map_path)

            return map_path

        except Exception as e:
            self.logger.error(f"Ошибка создания карты следа: {e}")
            return None

    async def export_to_json(self, search_data: dict):
        """Экспорт данных в JSON формат для дальнейшего анализа"""
        self.logger.info("Экспорт данных в JSON")

        try:
            username = search_data.get('username', 'unknown')
            export_data = {
                'metadata': {
                    'generated': datetime.now().isoformat(),
                    'target': username,
                    'version': 'OSINT Bot v1.0'
                },
                'data': search_data
            }

            json_path = f"{self.output_dir}/{username}_data.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)

            return json_path

        except Exception as e:
            self.logger.error(f"Ошибка экспорта в JSON: {e}")
            return None


# Глобальные функции
_visualizer = None


async def get_visualizer():
    global _visualizer
    if _visualizer is None:
        _visualizer = OSINTVisualizer()
    return _visualizer


async def generate_relationship_graph(username: str, data: dict):
    visualizer = await get_visualizer()
    return await visualizer.create_relationship_graph(username, data)


async def generate_osint_report(data: dict):
    visualizer = await get_visualizer()
    return await visualizer.generate_comprehensive_report(data)


async def export_osint_data(data: dict):
    visualizer = await get_visualizer()
    return await visualizer.export_to_json(data)