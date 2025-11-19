# app/routes/auth.py
from fastapi import APIRouter, HTTPException, status, Depends
from app.models.operator import Operator
from app.schemas.operator import OperatorLogin, OperatorResponse
from ..db import get_db
from ..db import get_db_dep
from datetime import datetime
import uuid
import pymysql

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/login")
async def login(
    operator: OperatorLogin,
    conn: pymysql.connections.Connection = Depends(get_db_dep)
):
    """与前端完全对齐的登录接口"""
    try:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT id, phone, password FROM operators WHERE phone = %s AND is_active = 1",
            (operator.phone,)
        )
        db_user = cursor.fetchone()

        if not db_user:
            raise HTTPException(
                status_code=401,
                detail="该手机号未注册或账户已被禁用"
            )

        # 密码校验（若已使用 bcrypt 则改为 checkpw）
        if db_user["password"] != operator.password:
            raise HTTPException(
                status_code=401,
                detail="手机号或密码错误"
            )

        return {
            "success": True,
            "message": "登录成功",
            "data": {"phone": db_user["phone"]}
        }

    except HTTPException:
        raise  # 已定义的错误直接抛
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"服务器内部错误: {str(e)}"
        )


@router.post("/register")
async def register(operator: Operator, conn: pymysql.connections.Connection = Depends(get_db_dep)):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM operators WHERE phone = %s", (operator.phone,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="手机号已存在")

    operator_id = str(uuid.uuid4().hex[:24])
    cursor.execute(
        """
        INSERT INTO operators (id, phone, password, is_active, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            operator_id,
            operator.phone,
            operator.password,
            operator.is_active,
            datetime.utcnow().isoformat(),
            datetime.utcnow().isoformat()
        )
    )
    conn.commit()
    return {"message": "操作人员注册成功", "id": operator_id}