import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import importlib
import pkgutil
import datetime

# Добавляем путь к корню проекта
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def run_all_etl():
    start_time = datetime.datetime.now()
    print(f"\n🚀 Starting AgroMarket ETL ({start_time:%Y-%m-%d %H:%M:%S})")

    package = "etl"
    results = {}
    validation_reports = []
    success_count = 0
    fail_count = 0

    for _, modname, _ in pkgutil.iter_modules([package]):
        if modname.startswith("etl_") and modname not in ["etl_auto_loader", "run_all_etl"]:
            try:
                module = importlib.import_module(f"{package}.{modname}")

                # Ищем функцию вида run_*_etl
                func = None
                for attr in dir(module):
                    if attr.startswith("run_") and attr.endswith("_etl"):
                        func = getattr(module, attr)
                        break

                if not func:
                    print(f"⚠️ No run_*_etl function found in {modname}")
                    continue

                print(f"▶ Running {modname} ...")
                result = func() or {}

                # --- анализ результата ---
                rows = result.get("rows", 0)
                status = result.get("status", "ok")
                validation = result.get("validation")

                if validation:
                    validation_reports.append(validation)

                results[modname] = {"status": status, "rows": rows}
                print(f"✅ {modname} completed ({rows} rows)\n")
                success_count += 1

            except Exception as e:
                print(f"❌ {modname} failed:", e)
                results[modname] = {"status": "error", "error": str(e)}
                fail_count += 1

    duration = (datetime.datetime.now() - start_time).seconds
    print(f"\n🎯 All ETL jobs finished in {duration} sec.")
    print(f"✅ Success: {success_count} | ❌ Failed: {fail_count}\n")

    # --- 🧾 Отчёт по валидации ---
    if validation_reports:
        print("📋 Validation Summary:")
        print("-" * 70)
        print(f"{'Dataset':<20}{'Start':<8}{'End':<8}{'Duplicates':<12}{'Outliers':<10}")
        print("-" * 70)
        for rep in validation_reports:
            print(f"{rep['dataset']:<20}{rep['start_rows']:<8}{rep['end_rows']:<8}{rep['duplicates_removed']:<12}{rep['outliers_removed']:<10}")
        print("-" * 70)

        # 💾 сохраняем CSV-отчёт
        try:
            import pandas as pd
            pd.DataFrame(validation_reports).to_csv("validation_summary.csv", index=False)
            print("🧾 Saved validation summary → validation_summary.csv")
        except Exception as e:
            print("⚠️ Could not save CSV report:", e)

    return results

if __name__ == "__main__":
    run_all_etl()
