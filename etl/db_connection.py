import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from sqlalchemy import create_engine

def get_gp_connection():
    import psycopg2
    return psycopg2.connect(
        host="localhost",
        port=5433,        # порт твоего контейнера Greenplum
        dbname="agro_db",
        user="gpadmin",   # логин по умолчанию в Greenplum
        password="gpadmin"  # пароль (если не меняла)
    )

def get_gp_sqlalchemy_engine():
    """
    Возвращает SQLAlchemy engine для Pandas + Greenplum
    """
    return create_engine("postgresql+psycopg2://gpadmin:gpadmin@localhost:5433/agro_db")
