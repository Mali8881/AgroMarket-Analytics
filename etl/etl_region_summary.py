import psycopg2
from etl.db_connection import get_gp_connection

def run_region_summary_etl():
    print("📊 Rebuilding analytical view dw.region_summary...")

    conn = get_gp_connection()
    conn.set_client_encoding("UTF8")
    cur = conn.cursor()

    cur.execute("""
        DROP VIEW IF EXISTS dw.region_summary CASCADE;

        CREATE OR REPLACE VIEW dw.region_summary AS
        SELECT
            r.region_id,
            r.region_name,
            COALESCE(SUM(s.units_sold * s.price_value), 0) AS total_revenue,
            COALESCE(SUM(s.units_sold), 0) AS total_units,
            COALESCE(AVG(s.price_value), 0) AS avg_price,
            (SELECT AVG(avg_temp) FROM dw.dim_weather) AS avg_temperature,
            COALESCE(AVG(l.transport_cost + l.fuel_cost), 0) AS avg_logistics_cost
        FROM dw.fact_sales s
        LEFT JOIN dw.dim_regions r ON s.region_id = r.region_id
        LEFT JOIN dw.dim_logistics l ON l.region_id = r.region_id
        GROUP BY r.region_id, r.region_name
        ORDER BY total_revenue DESC;
    """)

    conn.commit()
    cur.close()
    conn.close()

    print("✅ View dw.region_summary successfully recreated.")
    return {"status": "ok"}

if __name__ == "__main__":
    run_region_summary_etl()
