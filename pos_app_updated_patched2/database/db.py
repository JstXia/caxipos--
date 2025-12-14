# database/db.py
import mysql.connector
from mysql.connector import pooling
from contextlib import contextmanager

# EDIT DB_CONFIG to match your MySQL/XAMPP
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",
    "database": "caxipos",
    "port": 3306,
    "charset": "utf8mb4"
}

pool = pooling.MySQLConnectionPool(pool_name="caxipos_pool", pool_size=5, **DB_CONFIG)

@contextmanager
def get_conn_cursor():
    conn = pool.get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        yield conn, cur
    finally:
        try:
            cur.close()
        except:
            pass
        try:
            conn.close()
        except:
            pass
