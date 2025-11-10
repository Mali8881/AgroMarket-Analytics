import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import psycopg2
import logging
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
# 🧩 Проверка DataFrame
# ===============================
def validate_dataframe(df, name):
    """Проверяет данные и пишет проблемы в лог."""
    if df.isnull().values.any():
        missing = df.isnull().sum().to_dict()
        logging.warning(f"⚠️ [{name}] Missing values: {missing}")

    if df.duplicated().any():
        dup_count = df.duplicated().sum()
        logging.warning(f"⚠️ [{name}] Found {dup_count} duplicate rows.")

    for col in ["units_sold", "price_value"]:
        if col in df.columns and (df[col] < 0).any():
            bad_rows = (df[col] < 0).sum()
            logging.warning(f"⚠️ [{name}] Column '{col}' has {bad_rows} negative values.")

    print(f"✅ Validation done for {name}")


# ===============================
# 🧾 Основной процесс ETL
# ===============================
def run_sales_etl():
    print("🧾 Extracting sales data…")

    # 1️⃣ Путь к файлу CSV
    base_dir = os.path.dirname(__file__)
    csv_path = os.path.join(base_dir, "..", "data", "incoming", "sales.csv")

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"❌ File not found: {os.path.abspath(csv_path)}")

    # 2️⃣ Читаем CSV
    df = pd.read_csv(csv_path)
    print(f"✅ Extracted {len(df)} rows from {csv_path}")

    # 🧩 Если вдруг Series — преобразуем обратно
    if isinstance(df, pd.Series):
        df = df.to_frame().T

    # 🧹 Очистка текстовых символов
    df = df.map(

        lambda x: x.replace("–", "-").encode("utf-8", errors="ignore").decode("utf-8")
        if isinstance(x, str) else x
    )
    print("🧩 Cleaned non-ASCII characters (–, etc.)")

    # 3️⃣ Проверяем и чистим
    df, validation_report = validate_and_clean(df, "sales_data")

    # На всякий случай ещё раз
    if isinstance(df, pd.Series):
        df = df.to_frame().T

    validate_dataframe(df, "sales_data")

    # 4️⃣ Подключаемся к Greenplum
    conn = get_gp_connection()
    cur = conn.cursor()

    # 5️⃣ Создаём staging таблицу
    cur.execute("""
        CREATE SCHEMA IF NOT EXISTS stg;
        CREATE TABLE IF NOT EXISTS stg.stg_sales (
            product_id INT,
            region_id INT,
            units_sold NUMERIC,
            price_value NUMERIC,
            sale_date DATE
        );
    """)
    
    # Очищаем staging
    cur.execute("TRUNCATE stg.stg_sales;")
    
    # Загружаем в staging
    print("📦 Загрузка данных в staging таблицу...")
    for _, r in df.iterrows():
        product_id = getattr(r, "product_id", None)
        region_id = getattr(r, "region_id", None)
        units_sold = float(r.units_sold) if hasattr(r, "units_sold") else 0
        price_value = float(r.price_value) if hasattr(r, "price_value") else 0
        sale_date = getattr(r, "sale_date", None)

        cur.execute("""
            INSERT INTO stg.stg_sales (product_id, region_id, units_sold, price_value, sale_date)
            VALUES (%s, %s, %s, %s, %s);
        """, (product_id, region_id, units_sold, price_value, sale_date))
    
    conn.commit()
    print(f"✅ Загружено {len(df)} строк в staging")
    
    # 6️⃣ Создаём/обновляем fact таблицу
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.fact_sales (
            sale_id SERIAL PRIMARY KEY,
            product_id INT REFERENCES dw.dim_products(product_id),
            region_id INT REFERENCES dw.dim_regions(region_id),
            weather_id INT REFERENCES dw.dim_weather(weather_id),
            currency_id INT REFERENCES dw.dim_currency(currency_id),
            sale_date DATE NOT NULL,
            units_sold NUMERIC CHECK (units_sold >= 0),
            price_value NUMERIC CHECK (price_value > 0),
            total_revenue NUMERIC,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Транзакционная загрузка из staging в fact
    print("🔄 Транзакционная загрузка из staging в fact_sales...")
    cur.execute("""
        BEGIN;
        TRUNCATE dw.fact_sales;
        
        INSERT INTO dw.fact_sales (product_id, region_id, sale_date, units_sold, price_value, total_revenue)
        SELECT 
            product_id,
            region_id,
            sale_date,
            units_sold,
            price_value,
            units_sold * price_value AS total_revenue
        FROM stg.stg_sales
        WHERE product_id IS NOT NULL 
          AND region_id IS NOT NULL
          AND sale_date IS NOT NULL
          AND units_sold >= 0
          AND price_value > 0;
        
        COMMIT;
    """)
    
    # Получаем количество загруженных строк
    cur.execute("SELECT COUNT(*) FROM dw.fact_sales;")
    loaded_rows = cur.fetchone()[0]

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Sales ETL completed. Loaded {loaded_rows} clean rows into fact_sales.")
    return {"status": "ok", "rows": loaded_rows, "validation": validation_report}


# ===============================
# 🚀 Точка входа
# ===============================
if __name__ == "__main__":
    result = run_sales_etl()
    print(result)
