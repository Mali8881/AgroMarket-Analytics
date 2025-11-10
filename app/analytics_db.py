import psycopg2


# --- 🔹 Основное подключение: PostgreSQL локально ---


import psycopg2

def get_connection():
    return psycopg2.connect(
        host="host.docker.internal",
        port=5433,
        database="agro_db",
        user="gpadmin",
        password="gpadmin",
        options='-c client_encoding=UTF8'  # ✅ вот это добавляем
    )

# --- 🔹 Альтернативное подключение: Greenplum в Docker ---
def get_gp_connection():
    return psycopg2.connect(
        host="localhost",
        port=5433,  # порт Greenplum (из docker ps)
        dbname="agro_db",
        user="gpadmin",
        password="",
        options='-c search_path=dw,public -c client_encoding=UTF8'
    )


# --- 🔹 Получить все строки ---
def fetch_all(query: str, use_gp=False):
    conn = get_gp_connection() if use_gp else get_connection()
    cur = conn.cursor()
    cur.execute(query)
    columns = [desc[0] for desc in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows


# --- 🔹 Получить одну строку ---
def fetch_one(query: str, use_gp=False):
    conn = get_gp_connection() if use_gp else get_connection()
    cur = conn.cursor()
    cur.execute(query)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row
