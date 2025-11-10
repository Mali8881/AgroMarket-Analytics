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

    for col in ["transport_cost", "fuel_cost"]:
        if col in df.columns and (df[col] < 0).any():
            bad_rows = (df[col] < 0).sum()
            logging.warning(f"⚠️ [{name}] Column '{col}' has {bad_rows} negative values.")

    print(f"✅ Validation done for {name}")


# ===============================
# 🚛 Основной процесс ETL
# ===============================
def run_logistics_etl():
    print("🚛 Extracting logistics data…")

    # 1️⃣ Читаем CSV-файл
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "incoming", "logistics.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"❌ File not found: {os.path.abspath(csv_path)}")

    # 🧾 Универсальная загрузка с защитой от кодировок
    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig", on_bad_lines="skip", low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, encoding="cp1251", on_bad_lines="skip", low_memory=False)

    print(f"✅ Extracted {len(df)} rows from {csv_path}")

    # 🧩 Если вдруг вернулся Series, превращаем обратно в DataFrame
    if isinstance(df, pd.Series):
        df = df.to_frame().T

    # 🧹 Очистка символов (удаляем длинные тире и не-ASCII)
    df = df.map(
        lambda x: x.replace("–", "-").encode("utf-8", errors="ignore").decode("utf-8")
        if isinstance(x, str) else x
    )

    print("🧩 Cleaned non-ASCII characters (–, etc.)")

    # 2️⃣ Проверяем и чистим
    df, validation_report = validate_and_clean(df, "logistics_data")

    if isinstance(df, pd.Series):
        df = df.to_frame().T

    validate_dataframe(df, "logistics_data")

    # 3️⃣ Подключаемся к Greenplum
    conn = get_gp_connection()
    conn.set_client_encoding('UTF8')  # ✅ Важно — до курсора
    cur = conn.cursor()

    # 4️⃣ Создаём таблицу, если нет
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.dim_logistics (
            logistics_id SERIAL PRIMARY KEY,
            region_id INT,
            route VARCHAR(100),
            transport_cost NUMERIC CHECK (transport_cost >= 0),
            fuel_cost NUMERIC CHECK (fuel_cost >= 0),
            date DATE
        );
    """)

    # 5️⃣ Очищаем и вставляем новые данные
    cur.execute("TRUNCATE dw.dim_logistics;")

    for _, r in df.iterrows():
        region_id = getattr(r, "region_id", None)
        route = getattr(r, "route", None)
        transport_cost = float(r.transport_cost) if hasattr(r, "transport_cost") else 0
        fuel_cost = float(r.fuel_cost) if hasattr(r, "fuel_cost") else 0
        date_value = getattr(r, "date", None)

        cur.execute("""
            INSERT INTO dw.dim_logistics (region_id, route, transport_cost, fuel_cost, date)
            VALUES (%s, %s, %s, %s, %s);
        """, (region_id, route, transport_cost, fuel_cost, date_value))

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Logistics ETL completed. Loaded {len(df)} clean rows.")
    return {"status": "ok", "rows": len(df), "validation": validation_report}


# ===============================
# 🚀 Точка входа
# ===============================
if __name__ == "__main__":
    result = run_logistics_etl()
    print(result)
