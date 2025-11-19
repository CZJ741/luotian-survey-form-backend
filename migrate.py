# migrate.py
import os
import pymysql
from dotenv import load_dotenv
from app.models.survey import create_survey_table
from app.models.operator import create_operator_table

# 加载 .env 文件
load_dotenv()

# MySQL 连接配置
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "2248962829")
MYSQL_DB = os.getenv("MYSQL_DB", "survey_db")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))

# 建立 MySQL 连接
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
    # 创建 surveys 表
    create_survey_table(conn)
    print("Surveys table created successfully.")

    # 创建 operators 表
    create_operator_table(conn)
    print("Operators table created successfully.")

except pymysql.Error as e:
    print(f"Error creating tables: {e}")

finally:
    # 关闭连接
    conn.close()
    print("Database connection closed.")