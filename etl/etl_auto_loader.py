import logging
from etl.etl_weather_data import run_weather_etl
from etl.etl_sales_data import run_sales_etl
from etl.etl_logistics_data import run_logistics_etl
from etl.etl_currency_data import run_currency_etl
from etl.etl_supply_data import run_supply_etl

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def run_all_etl():
    """Запуск всех ETL скриптов AgroMarket"""
    report = {}
    try:
        print("🚀 Starting AgroMarket ETL Pipeline")

        print("▶ Running etl_currency_data ...")
        report["currency"] = run_currency_etl()

        print("▶ Running etl_weather_data ...")
        report["weather"] = run_weather_etl()

        print("▶ Running etl_logistics_data ...")
        report["logistics"] = run_logistics_etl()

        print("▶ Running etl_sales_data ...")
        report["sales"] = run_sales_etl()

        print("▶ Running etl_supply_data ...")
        report["supply"] = run_supply_etl()

        print("🎉 All ETL jobs executed successfully!")
        return report

    except Exception as e:
        logging.error(f"❌ ETL pipeline failed: {e}")
        raise

if __name__ == "__main__":
    result = run_all_etl()
    print("📊 ETL Summary:", result)
