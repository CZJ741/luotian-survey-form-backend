from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from app.db import get_db_dep
from app.models.survey import SurveyDB, SurveyCreate
import pymysql
import logging
import json

router = APIRouter(prefix="/api/admin", tags=["后台管理"])

# 配置日志
logger = logging.getLogger(__name__)


@router.get("/surveys", response_model=List[SurveyDB])
async def list_surveys(
        page: int = Query(1, ge=1, description="页码"),
        size: int = Query(20, ge=1, le=200, description="每页数量"),
        search: Optional[str] = Query(None, description="搜索关键词"),
        conn: pymysql.connections.Connection = Depends(get_db_dep)
):
    """获取调查表列表（分页+搜索）"""
    offset = (page - 1) * size
    try:
        with conn.cursor() as cur:
            if search:
                # 支持按户主姓名、身份证号、电话搜索
                search_param = f"%{search}%"
                cur.execute("""
                    SELECT * FROM surveys 
                    WHERE householder LIKE %s OR householderIdNumber LIKE %s OR phone LIKE %s
                    ORDER BY submit_time DESC 
                    LIMIT %s OFFSET %s
                """, (search_param, search_param, search_param, size, offset))

                # 获取总数
                cur.execute("""
                    SELECT COUNT(*) as total FROM surveys 
                    WHERE householder LIKE %s OR householderIdNumber LIKE %s OR phone LIKE %s
                """, (search_param, search_param, search_param))
            else:
                cur.execute("""
                    SELECT * FROM surveys 
                    ORDER BY submit_time DESC 
                    LIMIT %s OFFSET %s
                """, (size, offset))

                # 获取总数
                cur.execute("SELECT COUNT(*) as total FROM surveys")

            rows = cur.fetchall()
            total_result = cur.fetchone()
            total = total_result['total'] if total_result else 0

            # 处理JSON字段
            json_fields = [
                "incomeSources", "familyMembers",
                "house_certificate_imgs", "forest_certificate_imgs",
                "farmland_certificate_imgs", "id_front_imgs", "id_back_imgs"
            ]

            processed_rows = []
            for row in rows:
                row_dict = dict(row)
                # JSON字段反序列化
                for field in json_fields:
                    if row_dict.get(field):
                        try:
                            row_dict[field] = json.loads(row_dict[field])
                        except:
                            row_dict[field] = []
                processed_rows.append(row_dict)

            return {
                "data": [SurveyDB(**row) for row in processed_rows],
                "pagination": {
                    "page": page,
                    "size": size,
                    "total": total,
                    "pages": (total + size - 1) // size
                }
            }

    except Exception as e:
        logger.error(f"获取调查表列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取数据失败")


@router.get("/surveys/{sid}", response_model=SurveyDB)
async def get_survey(sid: str, conn: pymysql.connections.Connection = Depends(get_db_dep)):
    """获取单条调查表详情"""
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM surveys WHERE id = %s", (sid,))
            row = cur.fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="记录不存在")

        # 处理JSON字段
        row_dict = dict(row)
        json_fields = [
            "incomeSources", "familyMembers",
            "house_certificate_imgs", "forest_certificate_imgs",
            "farmland_certificate_imgs", "id_front_imgs", "id_back_imgs"
        ]

        for field in json_fields:
            if row_dict.get(field):
                try:
                    row_dict[field] = json.loads(row_dict[field])
                except:
                    row_dict[field] = []

        return SurveyDB(**row_dict)

    except Exception as e:
        logger.error(f"获取调查表详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail="获取详情失败")


@router.put("/surveys/{sid}")
async def update_survey(sid: str, body: SurveyCreate, conn: pymysql.connections.Connection = Depends(get_db_dep)):
    """更新调查表"""
    try:
        with conn.cursor() as cur:
            # 检查记录是否存在
            cur.execute("SELECT id FROM surveys WHERE id = %s", (sid,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="记录不存在")

            # 准备数据
            data = body.dict(by_alias=True)

            # 处理JSON字段
            json_fields = [
                "incomeSources", "familyMembers",
                "house_certificate_imgs", "forest_certificate_imgs",
                "farmland_certificate_imgs", "id_front_imgs", "id_back_imgs"
            ]

            for field in json_fields:
                if data.get(field) is not None:
                    data[field] = json.dumps(data[field], ensure_ascii=False)
                else:
                    data[field] = json.dumps([])

            # 构建更新语句
            set_clause = ", ".join([f"{k} = %s" for k in data])
            sql = f"UPDATE surveys SET {set_clause} WHERE id = %s"

            cur.execute(sql, list(data.values()) + [sid])
            conn.commit()

            return {"success": True, "message": "更新成功"}

    except pymysql.err.IntegrityError as e:
        conn.rollback()
        if "Duplicate entry" in str(e):
            raise HTTPException(status_code=400, detail="数据冲突（如手机号或身份证号重复）")
        raise HTTPException(status_code=400, detail="数据完整性错误")
    except Exception as e:
        conn.rollback()
        logger.error(f"更新调查表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="更新失败")


@router.delete("/surveys/{sid}")
async def delete_survey(sid: str, conn: pymysql.connections.Connection = Depends(get_db_dep)):
    """删除调查表"""
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM surveys WHERE id = %s", (sid,))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="记录不存在")
            conn.commit()

        return {"success": True, "message": "删除成功"}

    except Exception as e:
        conn.rollback()
        logger.error(f"删除调查表失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除失败")