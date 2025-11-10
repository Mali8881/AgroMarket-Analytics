# etl/etl_validator.py
import logging
import pandas as pd
import numpy as np

def validate_and_clean(df: pd.DataFrame, dataset_name: str):
    """Проверяет и очищает датафрейм перед загрузкой в DWH."""
    start_rows = len(df)
    removed_duplicates = 0
    removed_outliers = 0

    logging.info(f"🧹 Validation started for {dataset_name} ({start_rows} rows)")

    # --- 1. Проверка пустых значений ---
    null_counts = df.isnull().sum()
    if null_counts.any():
        logging.warning(f"⚠️ Missing values detected:\n{null_counts[null_counts > 0]}")
        df = df.ffill().bfill()

    # --- 2. Удаление дубликатов ---
    removed_duplicates = df.duplicated().sum()
    if removed_duplicates > 0:
        df = df.drop_duplicates()
        logging.info(f"🧩 Removed {removed_duplicates} duplicates")

    # --- 3. Очистка текстовых колонок ---
    for col in df.select_dtypes(include="object"):
        df[col] = df[col].astype(str).str.strip().replace("–", "-")

    # --- 4. Удаление выбросов ---
    for col in df.select_dtypes(include=[np.number]):
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        mask = (df[col] >= q1 - 3*iqr) & (df[col] <= q3 + 3*iqr)
        removed_outliers += len(df) - mask.sum()
        df = df[mask]

    end_rows = len(df)
    logging.info(f"✅ Validation completed for {dataset_name}: {end_rows} clean rows.")

    # 🔹 Возвращаем не только df, но и отчёт
    report = {
        "dataset": dataset_name,
        "start_rows": start_rows,
        "end_rows": end_rows,
        "duplicates_removed": removed_duplicates,
        "outliers_removed": removed_outliers,
        "cleaned_rows": start_rows - end_rows
    }

    return df, report
