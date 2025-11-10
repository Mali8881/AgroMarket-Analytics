"""
🚀 Главный скрипт для запуска всех ETL процессов
Автор: Байзакова Малика
Проект: AgroMarket Analytics
"""

import sys
import os
import datetime
import logging
from pathlib import Path

# Добавляем путь к проекту
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Настройка логирования
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s — %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"etl_pipeline_{datetime.datetime.now().strftime('%Y%m%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def run_etl_all():
    """
    Запускает все ETL процессы последовательно с транзакционной загрузкой.
    Возвращает отчет о статусе выполнения.
    """
    start_time = datetime.datetime.now()
    print(f"\n{'='*60}")
    print(f"🚀 Запуск ETL Pipeline для AgroMarket Analytics")
    print(f"⏰ Время начала: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    results = {}
    success_count = 0
    fail_count = 0
    
    # Список ETL модулей для выполнения
    etl_modules = [
        ("etl.etl_currency_data", "run_currency_etl", "💰 Валютные курсы"),
        ("etl.etl_weather_data", "run_weather_etl", "🌦 Погодные данные"),
        ("etl.etl_logistics_data", "run_logistics_etl", "🚛 Логистические данные"),
        ("etl.etl_sales_data", "run_sales_etl", "📊 Данные о продажах"),
        ("etl.etl_market_prices", "run_market_etl", "💹 Рыночные цены"),
    ]
    
    for module_name, function_name, description in etl_modules:
        try:
            print(f"\n▶ {description}...")
            logging.info(f"Запуск: {module_name}.{function_name}")
            
            # Импорт модуля
            module = __import__(module_name, fromlist=[function_name])
            etl_function = getattr(module, function_name)
            
            # Выполнение ETL
            result = etl_function()
            
            # Анализ результата
            status = result.get("status", "unknown")
            rows = result.get("rows", 0)
            validation = result.get("validation", {})
            
            if status == "ok":
                print(f"✅ {description} — успешно ({rows} строк)")
                success_count += 1
                results[module_name] = {
                    "status": "✅",
                    "rows": rows,
                    "validation": validation
                }
            else:
                print(f"⚠️ {description} — предупреждение (статус: {status})")
                results[module_name] = {
                    "status": "⚠️",
                    "rows": rows,
                    "error": result.get("error", "Unknown error")
                }
                
        except ImportError as e:
            print(f"❌ {description} — ошибка импорта: {e}")
            logging.error(f"Import error in {module_name}: {e}")
            fail_count += 1
            results[module_name] = {
                "status": "❌",
                "error": f"Import error: {str(e)}"
            }
        except Exception as e:
            print(f"❌ {description} — ошибка выполнения: {e}")
            logging.error(f"Error in {module_name}.{function_name}: {e}", exc_info=True)
            fail_count += 1
            results[module_name] = {
                "status": "❌",
                "error": str(e)
            }
    
    # Итоговый отчет
    end_time = datetime.datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print(f"\n{'='*60}")
    print(f"📊 Итоговый отчет ETL Pipeline")
    print(f"{'='*60}")
    print(f"✅ Успешно: {success_count}")
    print(f"❌ Ошибок: {fail_count}")
    print(f"⏱️ Время выполнения: {duration:.2f} секунд")
    print(f"{'='*60}\n")
    
    # Детальный отчет
    print("Детализация по модулям:")
    for module_name, result in results.items():
        status_icon = result.get("status", "?")
        rows = result.get("rows", 0)
        error = result.get("error", "")
        print(f"  {status_icon} {module_name}: {rows} строк" + (f" — {error}" if error else ""))
    
    # Сохранение отчета
    report = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat(),
        "duration_seconds": duration,
        "success_count": success_count,
        "fail_count": fail_count,
        "results": results
    }
    
    return report

if __name__ == "__main__":
    try:
        report = run_etl_all()
        print("\n🎉 ETL Pipeline завершен!")
        sys.exit(0 if report["fail_count"] == 0 else 1)
    except KeyboardInterrupt:
        print("\n⚠️ Прервано пользователем")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        logging.critical(f"Critical error in run_etl_all: {e}", exc_info=True)
        sys.exit(1)

