"""
📊 Генератор итогового отчета для AgroMarket Analytics
Автор: Байзакова Малика
"""

import sys
import os
from datetime import datetime
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.analytics_db import fetch_all, get_gp_connection
import psycopg2

def generate_report():
    """Генерирует итоговый отчет в формате Markdown."""
    
    print("📊 Генерация итогового отчета...")
    
    try:
        # Подключение к БД
        conn = get_gp_connection()
        cur = conn.cursor()
        
        # ============================================================
        # 1. Средние цены по регионам
        # ============================================================
        cur.execute("""
            SELECT 
                region_name,
                avg_price,
                min_price,
                max_price,
                records_count
            FROM dw.avg_price_by_region
            ORDER BY avg_price DESC;
        """)
        region_prices = cur.fetchall()
        
        # ============================================================
        # 2. Средние цены по категориям
        # ============================================================
        cur.execute("""
            SELECT 
                product_name,
                avg_price,
                min_price,
                max_price,
                records_count
            FROM dw.avg_price_by_category
            ORDER BY avg_price DESC;
        """)
        category_prices = cur.fetchall()
        
        # ============================================================
        # 3. Корреляция температуры и цен
        # ============================================================
        cur.execute("""
            SELECT 
                region_name,
                avg_temp,
                avg_price,
                temp_price_correlation,
                records_count
            FROM dw.weather_price_impact
            ORDER BY ABS(temp_price_correlation) DESC;
        """)
        weather_impact = cur.fetchall()
        
        # ============================================================
        # 4. Влияние логистики на себестоимость
        # ============================================================
        cur.execute("""
            SELECT 
                r.region_name,
                AVG(l.transport_cost) AS avg_transport_cost,
                AVG(l.fuel_cost) AS avg_fuel_cost,
                AVG(l.transport_cost + l.fuel_cost) AS total_logistics_cost,
                COUNT(*) AS records_count
            FROM dw.dim_logistics l
            JOIN dw.dim_regions r ON l.region_id = r.region_id
            GROUP BY r.region_name
            ORDER BY total_logistics_cost DESC;
        """)
        logistics_data = cur.fetchall()
        
        # ============================================================
        # 5. Общая статистика
        # ============================================================
        cur.execute("""
            SELECT 
                COUNT(DISTINCT p.product_id) AS total_products,
                COUNT(DISTINCT r.region_id) AS total_regions,
                COUNT(*) AS total_price_records,
                AVG(pr.price_value) AS overall_avg_price
            FROM dw.fact_prices pr
            JOIN dw.dim_products p ON pr.product_id = p.product_id
            JOIN dw.dim_regions r ON pr.region_id = r.region_id;
        """)
        overall_stats = cur.fetchone()
        
        cur.close()
        conn.close()
        
        # ============================================================
        # Формирование отчета
        # ============================================================
        report_content = f"""# 📊 Итоговый отчет: AgroMarket Analytics

**Автор:** Байзакова Малика  
**Дата генерации:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 📈 Общая статистика

- **Всего продуктов:** {overall_stats[0] if overall_stats else 'N/A'}
- **Всего регионов:** {overall_stats[1] if overall_stats else 'N/A'}
- **Всего записей о ценах:** {overall_stats[2] if overall_stats else 'N/A'}
- **Средняя цена по всем данным:** {overall_stats[3]:.2f} KGS (если доступно)

---

## 💰 Средние цены по регионам

| Регион | Средняя цена (KGS) | Мин. цена | Макс. цена | Записей |
|--------|-------------------|-----------|------------|---------|
"""
        
        for row in region_prices:
            report_content += f"| {row[0]} | {row[1]:.2f} | {row[2]:.2f} | {row[3]:.2f} | {row[4]} |\n"
        
        report_content += "\n---\n\n## 🏷️ Средние цены по категориям продуктов\n\n"
        report_content += "| Категория | Средняя цена (KGS) | Мин. цена | Макс. цена | Записей |\n"
        report_content += "|-----------|-------------------|-----------|------------|---------|\n"
        
        for row in category_prices:
            report_content += f"| {row[0]} | {row[1]:.2f} | {row[2]:.2f} | {row[3]:.2f} | {row[4]} |\n"
        
        report_content += "\n---\n\n## 🌦 Влияние температуры на цены\n\n"
        report_content += "| Регион | Средняя температура (°C) | Средняя цена (KGS) | Корреляция | Записей |\n"
        report_content += "|--------|-------------------------|-------------------|------------|---------|\n"
        
        for row in weather_impact:
            correlation = row[3] if row[3] is not None else 0
            correlation_str = f"{correlation:.4f}" if correlation else "N/A"
            report_content += f"| {row[0]} | {row[1]:.2f} | {row[2]:.2f} | {correlation_str} | {row[4]} |\n"
        
        report_content += "\n**Интерпретация корреляции:**\n"
        report_content += "- Близко к +1: Прямая зависимость (чем выше температура, тем выше цена)\n"
        report_content += "- Близко к -1: Обратная зависимость (чем выше температура, тем ниже цена)\n"
        report_content += "- Близко к 0: Нет значимой связи\n\n"
        
        report_content += "---\n\n## 🚛 Влияние логистики на себестоимость\n\n"
        report_content += "| Регион | Средние транспортные расходы | Средние расходы на топливо | Общие логистические расходы | Записей |\n"
        report_content += "|--------|----------------------------|---------------------------|----------------------------|---------|\n"
        
        for row in logistics_data:
            report_content += f"| {row[0]} | {row[1]:.2f} KGS | {row[2]:.2f} KGS | {row[3]:.2f} KGS | {row[4]} |\n"
        
        report_content += "\n---\n\n## 💡 Рекомендации по оптимизации транспортных затрат\n\n"
        
        # Анализ и рекомендации
        if logistics_data:
            max_cost_region = max(logistics_data, key=lambda x: x[3] if x[3] else 0)
            min_cost_region = min(logistics_data, key=lambda x: x[3] if x[3] else 0)
            
            report_content += f"### 🎯 Ключевые выводы:\n\n"
            report_content += f"1. **Регион с наибольшими логистическими затратами:** {max_cost_region[0]} ({max_cost_region[3]:.2f} KGS)\n"
            report_content += f"   - Рекомендация: Рассмотреть альтернативные маршруты или оптимизацию загрузки транспорта\n\n"
            
            report_content += f"2. **Регион с наименьшими логистическими затратами:** {min_cost_region[0]} ({min_cost_region[3]:.2f} KGS)\n"
            report_content += f"   - Рекомендация: Использовать опыт данного региона для оптимизации других маршрутов\n\n"
            
            avg_logistics = sum(row[3] for row in logistics_data if row[3]) / len([r for r in logistics_data if r[3]])
            report_content += f"3. **Средние логистические затраты:** {avg_logistics:.2f} KGS\n"
            report_content += f"   - Рекомендация: Регионы с затратами выше среднего требуют особого внимания\n\n"
        
        report_content += "### 📋 Общие рекомендации:\n\n"
        report_content += "1. **Оптимизация маршрутов:** Провести анализ всех маршрутов и выявить возможности консолидации грузов\n"
        report_content += "2. **Управление топливом:** Внедрить систему мониторинга расхода топлива и обучение водителей экономичному вождению\n"
        report_content += "3. **Планирование поставок:** Использовать прогнозирование спроса для оптимизации частоты и объемов поставок\n"
        report_content += "4. **Партнерства:** Рассмотреть возможность совместных перевозок с другими производителями\n"
        
        report_content += "\n---\n\n## 📊 Методология\n\n"
        report_content += "Данный отчет сгенерирован на основе данных из Data Warehouse (DW) проекта AgroMarket Analytics.\n"
        report_content += "Использована архитектура Snowflake/Star Schema с факт-таблицами и измерениями.\n"
        report_content += "Все расчеты выполнены с использованием аналитических представлений (Views) в схеме `dw`.\n"
        
        report_content += f"\n---\n\n*Отчет сгенерирован автоматически {datetime.now().strftime('%d.%m.%Y в %H:%M:%S')}*\n"
        
        # Сохранение отчета
        report_dir = Path("reports")
        report_dir.mkdir(exist_ok=True)
        
        report_file = report_dir / f"report_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_file.write_text(report_content, encoding='utf-8')
        
        print(f"✅ Отчет успешно сгенерирован: {report_file}")
        return str(report_file)
        
    except Exception as e:
        print(f"❌ Ошибка при генерации отчета: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    generate_report()

