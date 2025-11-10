import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pandas as pd
from sqlalchemy import create_engine
from etl.db_connection import get_gp_sqlalchemy_engine  # ✅ добавь в db_connection
from etl.etl_validator import validate_and_clean

def run_market_etl():
    print("📊 Updating market prices ...")
    engine = create_engine(
        "postgresql+psycopg2://postgres:malika2005@localhost:5432/agro_db?options=-csearch_path%3Ddw,public"
    )

    # читаем факт-таблицу
    df = pd.read_sql_query("SELECT * FROM dw.fact_prices;", engine)
    df, validation_report = validate_and_clean(df, "market_prices")

    # создаем staging-копию
    df.to_sql('stg_prices', engine, schema='stg', if_exists='replace', index=False)
    print("🧩 Loaded raw prices into stg.stg_prices")

    conn = engine.raw_connection()
    cur = conn.cursor()

    # создаем представление средней цены по регионам
    cur.execute("""
        CREATE OR REPLACE VIEW dw.avg_price_by_region AS
        SELECT 
            r.region_name, 
            ROUND(AVG(p.price_value)::numeric, 2) AS avg_price, 
            COUNT(*) AS records_count
        FROM dw.fact_prices p
        JOIN dw.dim_regions r ON p.region_id = r.region_id
        GROUP BY r.region_name;
    """)

    # создаем представление средней цены по категориям
    cur.execute("""
        CREATE OR REPLACE VIEW dw.avg_price_by_category AS
        SELECT 
            c.category_name, 
            ROUND(AVG(p.price_value)::numeric, 2) AS avg_price, 
            COUNT(*) AS records_count
        FROM dw.fact_prices p
        JOIN dw.dim_products pr ON p.product_id = pr.product_id
        JOIN dw.dim_product_categories c ON pr.category_id = c.category_id
        GROUP BY c.category_name;
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("✅ Market ETL done.")
    return {"status": "ok", "rows": len(df), "validation": validation_report}
