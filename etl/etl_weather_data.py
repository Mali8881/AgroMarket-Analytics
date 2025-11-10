import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import requests
import psycopg2
import logging
from datetime import datetime
from etl.db_connection import get_gp_connection     # ✅ подключаем Greenplum
from etl.etl_validator import validate_and_clean    # ✅ подключаем валидатор
from datetime import date

# ===============================
# 🔧 Настройка логов
# ===============================
logging.basicConfig(
    filename="etl_validation.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ===============================
# 🌦 Основной ETL-процесс
# ===============================
def run_weather_etl():
    print("🌦 Extracting weather data from Open-Meteo…")

    # 1️⃣ Получаем данные с API
    url = (
        "https://api.open-meteo.com/v1/forecast?"
        "latitude=40.53&longitude=72.79&"
        "daily=temperature_2m_max,precipitation_sum&"
        "timezone=Asia/Bishkek"
    )
    data = requests.get(url).json()

    # 2️⃣ Формируем DataFrame
    df = pd.DataFrame({
        "weather_date": data["daily"]["time"],
        "avg_temp": data["daily"]["temperature_2m_max"],
        "precipitation": data["daily"]["precipitation_sum"]
    })
    print(f"✅ Extracted {len(df)} rows.")


    # ❗ Фильтруем только фактические данные — без будущих дат
    df["weather_date"] = pd.to_datetime(df["weather_date"])
    before_rows = len(df)
    df = df[df["weather_date"].dt.date <= date.today()]
    after_rows = len(df)

    print(f"🧹 Filtered out {before_rows - after_rows} future rows. Remaining: {after_rows}")

    # 3️⃣ Проверка и очистка данных
    df, validation_report = validate_and_clean(df, "weather_data")

    # 4️⃣ Дополнительная базовая проверка на аномалии (через validate_dataframe)
    validate_dataframe(df, "weather_data")

    # 5️⃣ Подключаемся к Greenplum
    conn = get_gp_connection()
    cur = conn.cursor()

    # Создание таблицы, если её нет
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.dim_weather (
            weather_id SERIAL PRIMARY KEY,
            weather_date DATE,
            avg_temp NUMERIC,
            precipitation NUMERIC
        );
    """)
    cur.execute("TRUNCATE dw.dim_weather;")

    # 6️⃣ Загрузка очищенных данных
    for _, r in df.iterrows():
        cur.execute("""
            INSERT INTO dw.dim_weather (weather_date, avg_temp, precipitation)
            VALUES (%s, %s, %s);
        """, (r.weather_date, float(r.avg_temp), float(r.precipitation)))

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Weather ETL completed. Loaded {len(df)} clean rows.")
    return {"status": "ok", "rows": len(df), "validation": validation_report}


# ===============================
# 🧩 Локальная функция проверки
# ===============================
def validate_dataframe(df, name):
    """Проверяет DataFrame и записывает проблемы в лог."""
    # Проверка на пропуски
    if df.isnull().values.any():
        missing = df.isnull().sum().to_dict()
        logging.warning(f"⚠️ [{name}] Missing values: {missing}")

    # Проверка на дубликаты
    if df.duplicated().any():
        dup_count = df.duplicated().sum()
        logging.warning(f"⚠️ [{name}] Found {dup_count} duplicate rows.")

    # Проверка на выбросы
    numeric_cols = df.select_dtypes(include=["int64", "float64"]).columns
    for col in numeric_cols:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = ((df[col] < lower) | (df[col] > upper)).sum()
        if outliers > 0:
            logging.warning(f"⚠️ [{name}] Column '{col}' has {outliers} outliers.")

    print(f"✅ Validation done for {name}")


# ===============================
# 🚀 Точка входа
# ===============================
if __name__ == "__main__":
    result = run_weather_etl()
    print(result)
