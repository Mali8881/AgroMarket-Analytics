import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import numpy as np
import psycopg2
import logging
from datetime import datetime, timedelta
from etl.db_connection import get_gp_connection
from etl.etl_validator import validate_and_clean


# ===============================
# 🔧 Настройка логов
# ===============================
logging.basicConfig(
    filename="etl_validation.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ===============================
# 📊 Основной процесс ETL
# ===============================
def run_demand_etl():
    print("📊 Generating synthetic demand data...")

    # 🔹 Создаём 100 строк искусственного спроса
    np.random.seed(42)
    regions = ["Bishkek", "Osh", "Naryn", "Talas", "Chui"]
    products = ["Potato", "Tomato", "Carrot", "Apple", "Wheat"]

    records = []
    start_date = datetime(2025, 1, 1)

    for i in range(100):
        region = np.random.choice(regions)
        product = np.random.choice(products)
        demand_index = round(np.random.uniform(0.5, 1.5), 2)
        season = np.random.choice(["Winter", "Spring", "Summer", "Autumn"])
        date = start_date + timedelta(days=np.random.randint(0, 300))

        records.append({
            "region_name": region,
            "product_name": product,
            "demand_index": demand_index,
            "season": season,
            "demand_date": date.date()
        })

    df = pd.DataFrame(records)
    print(f"✅ Generated {len(df)} synthetic rows")

    # 🧹 Валидация
    df, validation_report = validate_and_clean(df, "demand_data")

    # ✅ Подключение к Greenplum
    conn = get_gp_connection()
    conn.set_client_encoding("UTF8")
    cur = conn.cursor()

    # ✅ Создание таблицы в схеме dw
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.dim_demand (
            demand_id SERIAL PRIMARY KEY,
            region_name TEXT,
            product_name TEXT,
            demand_index NUMERIC CHECK (demand_index > 0),
            season TEXT,
            demand_date DATE
        );
    """)

    # ✅ Очистка таблицы и вставка новых данных
    cur.execute("TRUNCATE dw.dim_demand;")

    for _, r in df.iterrows():
        cur.execute("""
            INSERT INTO dw.dim_demand (region_name, product_name, demand_index, season, demand_date)
            VALUES (%s, %s, %s, %s, %s);
        """, (r.region_name, r.product_name, r.demand_index, r.season, r.demand_date))

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Demand ETL completed. Loaded {len(df)} clean rows.")
    return {"status": "ok", "rows": len(df), "validation": validation_report}


# ===============================
# 🚀 Точка входа
# ===============================
if __name__ == "__main__":
    result = run_demand_etl()
    print(result)
