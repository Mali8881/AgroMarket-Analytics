-- ============================================================
-- 🏗️ Инициализация Data Warehouse для AgroMarket Analytics
-- Архитектура: Snowflake/Star Schema
-- Автор: Байзакова Малика
-- ============================================================

-- Создание схем
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS dw;

-- ============================================================
-- 📦 DIMENSION TABLES (Измерения)
-- ============================================================

-- 1. Справочник продуктов
CREATE TABLE IF NOT EXISTS dw.dim_products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    unit VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Справочник регионов
CREATE TABLE IF NOT EXISTS dw.dim_regions (
    region_id SERIAL PRIMARY KEY,
    region_name VARCHAR(255) NOT NULL UNIQUE,
    latitude NUMERIC,
    longitude NUMERIC,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Погода по регионам и датам
CREATE TABLE IF NOT EXISTS dw.dim_weather (
    weather_id SERIAL PRIMARY KEY,
    region_id INT REFERENCES dw.dim_regions(region_id),
    weather_date DATE NOT NULL,
    avg_temp NUMERIC,
    min_temp NUMERIC,
    max_temp NUMERIC,
    precipitation NUMERIC,
    humidity NUMERIC,
    UNIQUE(region_id, weather_date)
);

-- 4. Транспортные расходы
CREATE TABLE IF NOT EXISTS dw.dim_logistics (
    logistics_id SERIAL PRIMARY KEY,
    region_id INT REFERENCES dw.dim_regions(region_id),
    route VARCHAR(255),
    transport_cost NUMERIC CHECK (transport_cost >= 0),
    fuel_cost NUMERIC CHECK (fuel_cost >= 0),
    distance_km NUMERIC,
    date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Валютные курсы
CREATE TABLE IF NOT EXISTS dw.dim_currency (
    currency_id SERIAL PRIMARY KEY,
    rate_date DATE NOT NULL,
    base_currency VARCHAR(10) NOT NULL,
    target_currency VARCHAR(10) NOT NULL,
    rate NUMERIC CHECK (rate > 0),
    UNIQUE(rate_date, base_currency, target_currency)
);

-- ============================================================
-- 📊 FACT TABLES (Факты)
-- ============================================================

-- 6. Факт-таблица продаж
CREATE TABLE IF NOT EXISTS dw.fact_sales (
    sale_id SERIAL PRIMARY KEY,
    product_id INT NOT NULL REFERENCES dw.dim_products(product_id),
    region_id INT NOT NULL REFERENCES dw.dim_regions(region_id),
    weather_id INT REFERENCES dw.dim_weather(weather_id),
    currency_id INT REFERENCES dw.dim_currency(currency_id),
    sale_date DATE NOT NULL,
    units_sold NUMERIC CHECK (units_sold >= 0),
    price_value NUMERIC CHECK (price_value > 0),
    total_revenue NUMERIC,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Факт-таблица рыночных цен
CREATE TABLE IF NOT EXISTS dw.fact_prices (
    price_id SERIAL PRIMARY KEY,
    product_id INT NOT NULL REFERENCES dw.dim_products(product_id),
    region_id INT NOT NULL REFERENCES dw.dim_regions(region_id),
    weather_id INT REFERENCES dw.dim_weather(weather_id),
    currency_id INT REFERENCES dw.dim_currency(currency_id),
    price_date DATE NOT NULL,
    price_value NUMERIC CHECK (price_value > 0),
    currency VARCHAR(10) DEFAULT 'KGS',
    source VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 🔍 ИНДЕКСЫ для оптимизации
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_fact_sales_product ON dw.fact_sales(product_id);
CREATE INDEX IF NOT EXISTS idx_fact_sales_region ON dw.fact_sales(region_id);
CREATE INDEX IF NOT EXISTS idx_fact_sales_date ON dw.fact_sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_fact_prices_product ON dw.fact_prices(product_id);
CREATE INDEX IF NOT EXISTS idx_fact_prices_region ON dw.fact_prices(region_id);
CREATE INDEX IF NOT EXISTS idx_fact_prices_date ON dw.fact_prices(price_date);
CREATE INDEX IF NOT EXISTS idx_dim_weather_region_date ON dw.dim_weather(region_id, weather_date);
CREATE INDEX IF NOT EXISTS idx_dim_logistics_region ON dw.dim_logistics(region_id);

-- ============================================================
-- 📈 ANALYTICAL VIEWS (Аналитические представления)
-- ============================================================

-- 1. Средняя цена по категориям
CREATE OR REPLACE VIEW dw.avg_price_by_category AS
SELECT 
    p.category AS product_name,
    ROUND(AVG(pr.price_value)::numeric, 2) AS avg_price,
    COUNT(*) AS records_count,
    MIN(pr.price_value) AS min_price,
    MAX(pr.price_value) AS max_price
FROM dw.fact_prices pr
JOIN dw.dim_products p ON pr.product_id = p.product_id
WHERE p.category IS NOT NULL
GROUP BY p.category;

-- 2. Средняя цена по регионам
CREATE OR REPLACE VIEW dw.avg_price_by_region AS
SELECT 
    r.region_name,
    ROUND(AVG(pr.price_value)::numeric, 2) AS avg_price,
    COUNT(*) AS records_count,
    MIN(pr.price_value) AS min_price,
    MAX(pr.price_value) AS max_price
FROM dw.fact_prices pr
JOIN dw.dim_regions r ON pr.region_id = r.region_id
GROUP BY r.region_name;

-- 3. Влияние температуры на цены
CREATE OR REPLACE VIEW dw.avg_price_by_weather AS
SELECT 
    w.weather_date,
    ROUND(AVG(w.avg_temp)::numeric, 2) AS avg_temp,
    ROUND(AVG(pr.price_value)::numeric, 2) AS avg_price,
    COUNT(*) AS records_count
FROM dw.fact_prices pr
JOIN dw.dim_weather w ON pr.weather_id = w.weather_id
WHERE w.avg_temp IS NOT NULL
GROUP BY w.weather_date
ORDER BY w.weather_date;

-- 4. Свод влияния погоды на цены по регионам
CREATE OR REPLACE VIEW dw.weather_price_impact AS
SELECT 
    r.region_name,
    ROUND(AVG(w.avg_temp)::numeric, 2) AS avg_temp,
    ROUND(AVG(pr.price_value)::numeric, 2) AS avg_price,
    COUNT(*) AS records_count,
    ROUND(CORR(w.avg_temp, pr.price_value)::numeric, 4) AS temp_price_correlation
FROM dw.fact_prices pr
JOIN dw.dim_regions r ON pr.region_id = r.region_id
JOIN dw.dim_weather w ON pr.weather_id = w.weather_id
WHERE w.avg_temp IS NOT NULL
GROUP BY r.region_name;

-- ============================================================
-- ✅ Готово!
-- ============================================================

