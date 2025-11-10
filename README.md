# 🌾 AgroMarket Analytics

**Аналитическая система агропродаж и цен для Кыргызстана**

Автор: **Байзакова Малика**

---

## 📋 Описание проекта

AgroMarket Analytics — это комплексная платформа для автоматизации сбора, очистки, хранения и аналитики данных по сельскохозяйственным рынкам. Система позволяет прогнозировать цены и анализировать влияние внешних факторов (погода, транспорт, валюта) на цену и продажи сельхозпродуктов.

---

## 🏗️ Архитектура

### Data Warehouse (Snowflake/Star Schema)

- **Схема `stg`**: Staging-таблицы для временного хранения сырых данных
- **Схема `dw`**: Data Warehouse с факт-таблицами и измерениями

### Структура данных

#### Dimension Tables (Измерения):
- `dw.dim_products` — справочник товаров
- `dw.dim_regions` — справочник регионов
- `dw.dim_weather` — погода по регионам и датам
- `dw.dim_logistics` — транспортные расходы
- `dw.dim_currency` — валютные курсы

#### Fact Tables (Факты):
- `dw.fact_sales` — фактические продажи
- `dw.fact_prices` — рыночные цены

#### Analytical Views:
- `dw.avg_price_by_category` — средняя цена по категориям
- `dw.avg_price_by_region` — средняя цена по регионам
- `dw.avg_price_by_weather` — влияние температуры на цены
- `dw.weather_price_impact` — свод влияния погоды

---

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка базы данных

1. Убедитесь, что PostgreSQL/Greenplum запущен на порту 5433
2. Создайте базу данных `agro_db`:
   ```sql
   CREATE DATABASE agro_db;
   ```
3. Инициализируйте схему Data Warehouse:
   ```bash
   psql -h localhost -p 5433 -U gpadmin -d agro_db -f etl/init_dw_schema.sql
   ```

### 3. Подготовка данных

Поместите CSV-файлы в папку `data/incoming/`:
- `sales.csv` — данные о продажах
- `market_prices.csv` — рыночные цены
- `logistics.csv` — логистические данные
- `weather.csv` — погодные данные (или будут загружены через API)
- `currency.csv` — валютные курсы (или будут загружены через API)

### 4. Запуск ETL процессов

```bash
python run_etl_all.py
```

Или запустите отдельные ETL скрипты:
```bash
python -m etl.etl_sales_data
python -m etl.etl_market_prices
python -m etl.etl_weather_data
python -m etl.etl_currency_data
python -m etl.etl_logistics_data
```

### 5. Запуск веб-приложения

```bash
python -m app.main
```

Или через uvicorn:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Приложение будет доступно по адресу: http://localhost:8000

---

## 📊 Веб-интерфейс

### Доступные страницы:

- **/** — Главная страница с общей аналитикой
- **/data** — Dashboard с фильтрами и графиками
- **/region** — Аналитика по регионам
- **/weather** — Влияние погоды на цены
- **/forecast** — Прогнозирование цен

### API эндпоинты:

- `GET /api/region_prices` — цены по регионам (с фильтрами)
- `GET /api/category_prices` — цены по категориям
- `GET /api/weather_prices` — данные о погоде и ценах
- `GET /api/weather_price_impact` — влияние погоды на цены
- `GET /run_all` — запуск всех ETL процессов

---

## 📈 Генерация отчета

Для создания итогового отчета выполните:

```bash
python generate_report.py
```

Отчет будет сохранен в папке `reports/` в формате Markdown.

---

## 🔧 Конфигурация

### Настройка подключения к БД

Отредактируйте файл `app/analytics_db.py` или `etl/db_connection.py`:

```python
def get_gp_connection():
    return psycopg2.connect(
        host="localhost",
        port=5433,
        dbname="agro_db",
        user="gpadmin",
        password="gpadmin"
    )
```

### Источники данных

- **Погода**: Open-Meteo API (https://api.open-meteo.com)
- **Валюта**: ExchangeRate API (https://api.exchangerate-api.com)

---

## 📁 Структура проекта

```
AgroMarket/
├── app/                    # FastAPI приложение
│   ├── main.py            # Главный файл приложения
│   ├── analytics_db.py    # Подключение к БД
│   ├── templates/         # HTML шаблоны
│   └── static/            # CSS, JS файлы
├── etl/                   # ETL скрипты
│   ├── init_dw_schema.sql # SQL скрипт инициализации
│   ├── etl_sales_data.py
│   ├── etl_market_prices.py
│   ├── etl_weather_data.py
│   ├── etl_currency_data.py
│   ├── etl_logistics_data.py
│   └── etl_validator.py   # Валидация данных
├── data/                  # Данные
│   ├── incoming/         # Входящие CSV файлы
│   └── clean/            # Очищенные данные
├── reports/              # Сгенерированные отчеты
├── logs/                 # Логи ETL процессов
├── run_etl_all.py        # Главный скрипт запуска ETL
├── generate_report.py     # Генератор отчетов
└── README.md             # Документация
```

---

## ✅ Проверка и валидация

### Проверка загрузки данных

После выполнения ETL проверьте:

1. Количество строк до/после ETL (логи в `logs/`)
2. Связи Foreign Key в БД
3. Корректность Views:
   ```sql
   SELECT * FROM dw.avg_price_by_region;
   SELECT * FROM dw.avg_price_by_category;
   SELECT * FROM dw.weather_price_impact;
   ```

### Тестирование API

```bash
# Проверка подключения к БД
curl http://localhost:8000/api/test_db

# Получение цен по регионам
curl http://localhost:8000/api/region_prices

# Запуск ETL через API
curl http://localhost:8000/run_all
```

---

## 🎯 Ключевые особенности

- ✅ **ETL-конвейер** с валидацией и очисткой данных
- ✅ **Data Warehouse** с архитектурой Snowflake/Star Schema
- ✅ **Транзакционная загрузка** данных
- ✅ **Аналитические представления** (Views) для быстрого доступа
- ✅ **Интерактивный веб-интерфейс** с фильтрами и графиками
- ✅ **Автоматическая генерация отчетов**
- ✅ **Логирование** всех операций

---

## 📝 Техническое задание

Полное ТЗ проекта находится в файле `TZ_AgroMarket_Analytics.md` (если создан).

---

## 🤝 Вклад в проект

Проект разработан в рамках учебного задания по анализу данных.

---

## 📄 Лицензия

Проект создан в образовательных целях.

---

## 👤 Автор

**Байзакова Малика**

---

*Последнее обновление: 2025*

