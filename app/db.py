# app/db.py
from contextlib import contextmanager
import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "2248962829")
MYSQL_DB = os.getenv("MYSQL_DB", "survey_db")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))

@contextmanager
def get_db():
    conn = pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        db=MYSQL_DB,
        port=MYSQL_PORT,
        cursorclass=pymysql.cursors.DictCursor,
        charset='utf8mb4'
    )
    try:
        yield conn
    finally:
        conn.close()

# ✅ 新增：FastAPI 专用依赖
def get_db_dep():
    with get_db() as conn:
        yield conn