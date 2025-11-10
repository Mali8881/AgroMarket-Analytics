import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pandas as pd
import os
from etl.db_connection import get_gp_connection  # ✅ подключение к Greenplum

def run_supply_etl():
    print("📦 Loading supply data from CSV...")

    # гарантируем, что папка для данных существует
    os.makedirs("data/incoming", exist_ok=True)
    path = "data/incoming/supply.csv"

    # если файла нет — создаём демо-данные
    if not os.path.exists(path):
        df_demo = pd.DataFrame({
            "product_name": ["Potato", "Cabbage"],
            "region_id": [101, 102],
            "quantity": [500, 800],
            "supply_date": ["2025-11-01", "2025-11-02"]
        })
        df_demo.to_csv(path, index=False, encoding="utf-8")
        print("🧾 Demo supply.csv generated.")

    # читаем CSV (важно: с кодировкой)
    df = pd.read_csv(path, encoding="utf-8")
    print("📦 Columns in supply.csv:", list(df.columns))

    # подключаемся к Greenplum
    conn = get_gp_connection()
    cur = conn.cursor()

    # создаём схему dw, если не существует
    cur.execute("CREATE SCHEMA IF NOT EXISTS dw;")

    # создаём таблицу поставок
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.fact_supply (
            id SERIAL PRIMARY KEY,
            region_id INT,
            product_name TEXT,
            quantity INT,
            supply_date DATE
        );
    """)

    # очищаем таблицу перед загрузкой
    cur.execute("TRUNCATE dw.fact_supply;")

    # вставляем строки
    for _, r in df.iterrows():
        cur.execute("""
            INSERT INTO dw.fact_supply (region_id, product_name, quantity, supply_date)
            VALUES (%s, %s, %s, %s);
        """, (
            int(r["region_id"]),
            r["product_name"],
            int(r["quantity"]),
            r["supply_date"]
        ))

    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ Supply ETL completed. Loaded {len(df)} rows.")
    return {"status": "ok", "rows": len(df)}
