from datetime import datetime
import pandas as pd
import psycopg2
import logging
from etl.db_connection import get_gp_connection
from etl.etl_validator import validate_and_clean
import requests

logging.basicConfig(filename="etl_validation.log", level=logging.INFO)

def run_currency_etl():
    print("💰 Extracting currency data (live API)…")

    try:
        url = "https://api.exchangerate-api.com/v4/latest/USD"
        response = requests.get(url)
        data = response.json()
        raw_date = data.get("time_last_update_utc", "")
        try:
            parsed_date = datetime.strptime(raw_date, "%a, %d %b %Y %H:%M:%S %Z").date()
        except:
            parsed_date = datetime.utcnow().date()

        rows = [
            {"rate_date": parsed_date, "base": "USD", "target": "KGS", "rate": data["rates"].get("KGS")},
            {"rate_date": parsed_date, "base": "USD", "target": "EUR", "rate": data["rates"].get("EUR")}
        ]

    except Exception as e:
        print("⚠️ API unavailable, using offline mock.")
        rows = [
            {"rate_date": datetime.utcnow().date(), "base": "USD", "target": "KGS", "rate": 89.5},
            {"rate_date": datetime.utcnow().date(), "base": "EUR", "target": "KGS", "rate": 95.2}
        ]

    df = pd.DataFrame(rows)
    df, validation_report = validate_and_clean(df, "currency_data")

    conn = get_gp_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dw.dim_currency (
            currency_id SERIAL PRIMARY KEY,
            rate_date DATE,
            base TEXT,
            target TEXT,
            rate NUMERIC CHECK (rate > 0)
        );
    """)
    cur.execute("TRUNCATE dw.dim_currency;")
    for _, r in df.iterrows():
        cur.execute("INSERT INTO dw.dim_currency (rate_date, base, target, rate) VALUES (%s, %s, %s, %s);",
                    (r.rate_date, r.base, r.target, r.rate))
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ Currency ETL completed ({len(df)} rows).")

if __name__ == "__main__":
    run_currency_etl()
