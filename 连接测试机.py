from sqlalchemy import create_engine
from sqlalchemy.sql import text

# 数据库连接配置
DATABASE_URL = "mysql+pymysql://root:2248962829@localhost:3306/survey_db"
engine = create_engine(DATABASE_URL)

def test_db_connection():
    try:
        # 尝试连接数据库并执行简单查询
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            print("数据库连接成功！",result)
            return True
    except Exception as e:
        print(f"数据库连接失败：{str(e)}")
        return False

# 在 FastAPI 启动时调用测试函数
if __name__ == "__main__":
    test_db_connection()