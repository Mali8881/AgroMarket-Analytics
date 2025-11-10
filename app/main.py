from __future__ import annotations
import datetime
import sys, os
import logging
import pathlib
import decimal
from typing import Optional
from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# ============================================================
#   🔧 Настройка путей
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# ============================================================
#   📦 Локальные модули
# ============================================================
from app.analytics_db import fetch_all
from etl.run_all_etl import run_all_etl
from etl.etl_market_prices import run_market_etl
from etl.etl_weather_data import run_weather_etl
from etl.etl_currency_data import run_currency_etl
from etl.etl_supply_data import run_supply_etl

# ============================================================
#   🧾 Логирование
# ============================================================
logging.basicConfig(
    filename="etl_pipeline.log",
    level=logging.INFO,
    format="%(asctime)s — %(levelname)s — %(message)s"
)

# ============================================================
#   ⚙️ FastAPI Инициализация
# ============================================================
app = FastAPI(title="AgroMarket Analytics")

BASE_PATH = pathlib.Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_PATH / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_PATH / "templates"))

# ============================================================
#   🧮 Утилиты конверсии типов
# ============================================================
from datetime import date, datetime

def convert_decimals(data):
    """Рекурсивно преобразует Decimal в float"""
    if isinstance(data, list):
        return [convert_decimals(x) for x in data]
    elif isinstance(data, dict):
        return {k: convert_decimals(v) for k, v in data.items()}
    elif isinstance(data, decimal.Decimal):
        return float(data)
    return data

def convert_dates_to_str(rows):
    """Преобразует даты и datetime в строки"""
    def convert_value(v):
        if isinstance(v, (date, datetime)):
            return v.isoformat()
        return v
    return [{k: convert_value(v) for k, v in row.items()} for row in rows]

# ============================================================
#   🌍 HTML-СТРАНИЦЫ
# ============================================================

# ============================================================
#   🌍 HTML-СТРАНИЦЫ (Исправлено)
# ============================================================

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    """Главная страница с общей сводкой."""
    try:
        # Загрузка данных для главной страницы
        avg_prices_region = fetch_all("SELECT * FROM dw.avg_price_by_region LIMIT 10;")
        avg_prices_category = fetch_all("SELECT * FROM dw.avg_price_by_category LIMIT 10;")
        avg_prices_weather = fetch_all("SELECT * FROM dw.avg_price_by_weather ORDER BY weather_date DESC LIMIT 10;")
        
        avg_prices_region = convert_decimals(avg_prices_region)
        avg_prices_category = convert_decimals(avg_prices_category)
        avg_prices_weather = convert_decimals(avg_prices_weather)

        logging.info(
            f"✅ Loaded dashboard base data: "
            f"{len(avg_prices_region)} regions, "
            f"{len(avg_prices_category)} categories, "
            f"{len(avg_prices_weather)} weather rows"
        )

        return templates.TemplateResponse("index.html", {
            "request": request,
            "region_prices": avg_prices_region,
            "category_prices": avg_prices_category,
            "weather_prices": avg_prices_weather,
            "last_updated": date.today(), 
            "products_count": len(avg_prices_category),
            "regions_count": len(avg_prices_region),
            "categories_count": len(avg_prices_category)
        })
    except Exception as e:
        logging.error(f"❌ Error loading home: {e}")
        return HTMLResponse(
            f"<h2 style='color:red;'>Error loading dashboard</h2><pre>{e}</pre>",
            status_code=500
        )

@app.get("/data", response_class=HTMLResponse)
def analytics_page(request: Request):
    """Региональная аналитика — интеграция с dw.region_summary"""
    try:
        region_data = fetch_all("""
            SELECT region_name, 
                   avg_price_value, 
                   avg_units_sold, 
                   avg_temperature, 
                   avg_transport_cost, 
                   avg_fuel_cost, 
                   avg_usd_kg_rate
            FROM dw.region_summary
            ORDER BY avg_price_value DESC;
        """)
        region_data = convert_decimals(region_data)
        return templates.TemplateResponse("data.html", {
            "request": request,
            "region_data": region_data,
            "title": "Regional Summary — AgroMarket Analytics"
        })
    except Exception as e:
        logging.error(f"❌ Error loading region summary: {e}")
        return HTMLResponse(
            f"<h2 style='color:red;'>Error loading region summary</h2><pre>{e}</pre>",
            status_code=500
        )

@app.get("/region", response_class=HTMLResponse)
def region_page(request: Request):
    """Страница аналитики по регионам."""
    return templates.TemplateResponse("region.html", {"request": request})

@app.get("/weather", response_class=HTMLResponse)
def weather_page(request: Request):
    """Страница влияния погоды на цены."""
    return templates.TemplateResponse("weather.html", {"request": request})

@app.get("/forecast", response_class=HTMLResponse)
def forecast_page(request: Request):
    """Страница прогноза цен."""
    return templates.TemplateResponse("forecast.html", {"request": request})

# ============================================================
#   📡 API-ЭНДПОИНТЫ
# ============================================================

@app.get("/api/test_db")
def test_db():
    """Проверка соединения с базой данных."""
    row = fetch_all("SELECT NOW() AS current_time;")[0]
    return {"status": "✅ Database connected", "time": str(row["current_time"])}

@app.get("/api/region_prices")
def api_region_prices(
    region: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None)
):
    """API для получения цен по регионам с фильтрами."""
    query = """
        SELECT 
            r.region_name,
            ROUND(AVG(pr.price_value)::numeric, 2) AS avg_price,
            MIN(pr.price_value) AS min_price,
            MAX(pr.price_value) AS max_price,
            COUNT(*) AS records_count
        FROM dw.fact_prices pr
        JOIN dw.dim_regions r ON pr.region_id = r.region_id
        WHERE 1=1
    """
    params = []
    if region:
        query += " AND r.region_name = %s"
        params.append(region)
    if date_from:
        query += " AND pr.price_date >= %s"
        params.append(date_from)
    if date_to:
        query += " AND pr.price_date <= %s"
        params.append(date_to)
    
    query += " GROUP BY r.region_name ORDER BY r.region_name;"
    
    if params:
        # Используем параметризованный запрос
        from app.analytics_db import get_gp_connection
        conn = get_gp_connection()
        cur = conn.cursor()
        cur.execute(query, params)
        columns = [desc[0] for desc in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        cur.close()
        conn.close()
    else:
        rows = fetch_all(query)
    
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"region_prices": rows}

@app.get("/regions", response_class=HTMLResponse)
def show_region_summary(request: Request):
    query = """
        SELECT region_name, avg_price_value, avg_units_sold,
               avg_transport_cost, avg_fuel_cost
        FROM dw.region_summary
        ORDER BY avg_price_value DESC;
    """
    regions = fetch_all(query)
    return templates.TemplateResponse("data.html", {
        "request": request,
        "regions": regions,
        "title": "Аналитика по регионам"
    })


@app.get("/api/category_prices")
def api_category_prices():
    rows = fetch_all("SELECT * FROM dw.avg_price_by_category;")
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"category_prices": rows}

@app.get("/api/weather_prices")
def api_weather_prices():
    rows = fetch_all("SELECT * FROM dw.avg_price_by_weather;")
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"weather_prices": rows}

@app.get("/api/weather_price_impact")
def api_weather_price_impact():
    rows = fetch_all("SELECT * FROM dw.weather_price_impact;")
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"weather_price_impact": rows}

@app.get("/api/supply_price_impact")
def api_supply_price_impact():
    rows = fetch_all("SELECT * FROM dw.supply_price_impact;")
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"supply_price_impact": rows}

@app.get("/api/currency_impact")
def api_currency_impact():
    rows = fetch_all("SELECT * FROM dw.currency_price_impact;")
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"currency_impact": rows}

@app.get("/api/multifactor_price_insights")
def api_multifactor_price_insights():
    rows = fetch_all("""
        SELECT
            r.region_name,
            p.product_name,
            ROUND(a.avg_price, 2) AS avg_price,
            ROUND(a.demand_index, 2) AS demand_index,
            ROUND(a.transport_cost, 2) AS transport_cost,
            ROUND(a.season_index, 2) AS season_index
        FROM dw.market_price_insights a
        JOIN dw.dim_regions r ON r.region_id = a.region_id
        JOIN dw.dim_products p ON p.product_id = a.product_id
        ORDER BY avg_price DESC
        LIMIT 50;
    """)
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"multifactor_insights": rows}

@app.get("/api/price_summary")
def get_price_summary(
    region: Optional[str] = Query(default=None),
    product: Optional[str] = Query(default=None)
):
    """Возвращает данные из dw.vw_price_summary с фильтрами region / product."""
    query = """
        SELECT region_name, product_name, avg_price, avg_temp, avg_currency, avg_sales
        FROM dw.vw_price_summary
        WHERE 1=1
    """
    params = []
    if region:
        query += " AND region_name = %s"
        params.append(region)
    if product:
        query += " AND product_name = %s"
        params.append(product)
    query += " ORDER BY region_name, product_name;"
    rows = fetch_all(query, params or None)
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"status": "ok", "count": len(rows), "rows": rows}

@app.get("/api/price_summary_filters")
def get_price_summary_filters():
    """Списки регионов и продуктов для фильтров."""
    regions = fetch_all("""
        SELECT DISTINCT region_name 
        FROM dw.vw_price_summary 
        WHERE region_name IS NOT NULL
        ORDER BY region_name;
    """)
    products = fetch_all("""
        SELECT DISTINCT product_name 
        FROM dw.vw_price_summary 
        WHERE product_name IS NOT NULL
        ORDER BY product_name;
    """)
    return {
        "regions": [r["region_name"] for r in regions],
        "products": [p["product_name"] for p in products],
    }

@app.get("/api/weather_price")
def get_weather_price():
    """Возвращает зависимость средней цены от температуры."""
    query = """
        SELECT weather_date, avg_price, avg_temp
        FROM dw.vw_weather_price
        ORDER BY weather_date;
    """
    rows = fetch_all(query)
    rows = convert_dates_to_str(convert_decimals(rows))
    return {"status": "ok", "count": len(rows), "rows": rows}

# ============================================================
#   ⚙️ ETL ЭНДПОИНТЫ
# ============================================================

@app.get("/run_all")
def run_all_endpoint():
    """Запуск всех ETL через API."""
    try:
        report = run_all_etl()
        return {"status": "✅ All ETL jobs executed", "details": report}
    except Exception as e:
        logging.error(f"❌ run_all_endpoint failed: {e}")
        return {"status": "❌ Failed", "error": str(e)}

# ============================================================
#   🚀 СТАРТОВЫЕ СОБЫТИЯ
# ============================================================

@app.on_event("startup")
async def startup_event():
    print("🚀 Автообновление данных AgroMarket при запуске сервера...")
    try:
        run_all_etl()
        print("✅ Данные успешно обновлены при старте!")
    except Exception as e:
        print("❌ Ошибка автообновления:", e)

# ============================================================
#   🧠 ЛОКАЛЬНЫЙ ЗАПУСК
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
