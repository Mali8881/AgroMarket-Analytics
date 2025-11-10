import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from pathlib import Path

# ===============================
# ⚙️ Настройки генерации
# ===============================
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "incoming"
DATA_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)
np.random.seed(42)

print("🌾 Generating synthetic Big Data for AgroMarket...")

# ===============================
# 1️⃣ Справочники (регионы, продукты)
# ===============================
regions = [
    "Бишкек", "Ош", "Джалал-Абад", "Талас", "Баткен", "Нарын", "Иссык-Куль"
]

products = [
    "Пшеница", "Ячмень", "Картофель", "Морковь", "Капуста",
    "Лук", "Мясо", "Молоко", "Сыр", "Масло", "Рис", "Кукуруза"
]

categories = {
    "Пшеница": "Зерновые", "Ячмень": "Зерновые", "Рис": "Зерновые", "Кукуруза": "Зерновые",
    "Картофель": "Овощи", "Морковь": "Овощи", "Капуста": "Овощи", "Лук": "Овощи",
    "Мясо": "Животноводство", "Молоко": "Животноводство", "Сыр": "Животноводство", "Масло": "Животноводство"
}

# -------------------------------
df_regions = pd.DataFrame({
    "region_id": range(1, len(regions) + 1),
    "region_name": regions
})
df_products = pd.DataFrame({
    "product_id": range(1, len(products) + 1),
    "product_name": products,
    "category": [categories[p] for p in products]
})

df_regions.to_csv(DATA_DIR / "regions.csv", index=False, encoding="utf-8-sig")
df_products.to_csv(DATA_DIR / "products.csv", index=False, encoding="utf-8-sig")
print("✅ Created regions.csv and products.csv")

# ===============================
# 2️⃣ Валютные данные (USD/KGS)
# ===============================
start_date = datetime(2025, 1, 1)
end_date = datetime(2025, 11, 1)
date_range = pd.date_range(start_date, end_date, freq="D")

currency_data = []
rate = 88.0
for d in date_range:
    rate += np.random.normal(0, 0.05)
    currency_data.append([d.date(), "USD", "KGS", round(rate, 2)])

df_currency = pd.DataFrame(currency_data, columns=["rate_date", "base", "target", "rate"])
df_currency.to_csv(DATA_DIR / "currency.csv", index=False, encoding="utf-8-sig")
print(f"✅ Created currency_bigdata.csv ({len(df_currency)} rows)")

# ===============================
# 3️⃣ Погодные данные (по регионам)
# ===============================
weather_data = []
for d in date_range:
    for region in regions:
        avg_temp = np.random.normal(15, 10)
        precip = abs(np.random.normal(2, 1))
        weather_data.append([region, d.date(), round(avg_temp, 1), round(precip, 2)])

df_weather = pd.DataFrame(weather_data, columns=["region_name", "weather_date", "avg_temp", "precipitation"])
df_weather.to_csv(DATA_DIR / "weather.csv", index=False, encoding="utf-8-sig")
print(f"✅ Created weather_bigdata.csv ({len(df_weather)} rows)")

# ===============================
# 4️⃣ Логистика
# ===============================
logistics_data = []
for d in date_range:
    for region in regions:
        transport = abs(np.random.normal(10000, 2000))
        fuel = abs(np.random.normal(3500, 500))
        logistics_data.append([region, f"Маршрут {region}", round(transport, 2), round(fuel, 2), d.date()])

df_logistics = pd.DataFrame(logistics_data, columns=["region_name", "route", "transport_cost", "fuel_cost", "date"])
df_logistics.to_csv(DATA_DIR / "logistics.csv", index=False, encoding="utf-8-sig")
print(f"✅ Created logistics_bigdata.csv ({len(df_logistics)} rows)")

# ===============================
# 5️⃣ Продажи (основная таблица)
# ===============================
sales_data = []
for d in date_range:
    for region in regions:
        for product in products:
            units = max(10, int(np.random.normal(200, 100)))
            base_price = {
                "Зерновые": 40, "Овощи": 30, "Животноводство": 80
            }[categories[product]]

            # влияние факторов
            temp_factor = np.random.normal(1 - 0.01 * abs(np.random.normal(5, 10)), 0.02)
            price = base_price * temp_factor + np.random.normal(0, 5)
            sales_data.append([
                region,
                product,
                units,
                d.date(),
                round(max(price, 5), 2)
            ])

df_sales = pd.DataFrame(sales_data, columns=["region_name", "product_name", "units_sold", "sale_date", "price_value"])
df_sales.to_csv(DATA_DIR / "sales.csv", index=False, encoding="utf-8-sig")
print(f"✅ Created sales.csv ({len(df_sales)} rows)")

# ===============================
# ✅ Финал
# ===============================
print("\n🎉 Big Data generation completed successfully!")
print(f"📂 Files saved to: {DATA_DIR}")
print(f"📈 Total generated: {len(df_sales):,} sales records, {len(df_weather):,} weather rows.")
