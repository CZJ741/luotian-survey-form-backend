# app/routes/survey.py

from fastapi import APIRouter, HTTPException, Query, Depends ,UploadFile , File, Form
from app.models.survey import SurveyCreate, SurveyDB
from fastapi.responses import JSONResponse
from typing import List
from ..db import get_db
from ..db import get_db_dep
from datetime import datetime
import pymysql
import logging
import shutil
import json
import uuid
import os
from pathlib import Path
from PIL import Image
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api", tags=["调查表"])


@router.post("/submit", response_model=SurveyDB)
async def create_survey(
    survey: SurveyCreate,
    conn: pymysql.connections.Connection = Depends(get_db_dep)
):
    cursor = conn.cursor()
    survey_id = str(uuid.uuid4().hex[:24])
    survey_data = survey.dict()
    survey_data["id"] = survey_id
    survey_data["submit_time"] = datetime.now().isoformat()
    print("SurveyDB 字段:", SurveyDB.__fields__.keys())

    # 1. JSON 字段序列化
    json_fields = [
        "incomeSources", "familyMembers",
        "house_certificate_imgs", "forest_certificate_imgs",
        "farmland_certificate_imgs", "id_front_imgs", "id_back_imgs"
    ]
    for field in json_fields:
        survey_data[field] = json.dumps(survey_data.get(field) or [], ensure_ascii=False)

    # 2. 构造插入语句
    columns = ", ".join(survey_data.keys())
    placeholders = ", ".join(["%s"] * len(survey_data))
    query = f"INSERT INTO surveys ({columns}) VALUES ({placeholders})"

    try:
        cursor.execute(query, list(survey_data.values()))
        conn.commit()

        # 3. 重新查出刚插入的数据
        cursor.execute("SELECT * FROM surveys WHERE id = %s", (survey_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=500, detail="数据插入失败")

        # 4. JSON 字段反序列化
        for field in json_fields:
            if row.get(field):
                try:
                    row[field] = json.loads(row[field])
                except Exception:
                    row[field] = []

        # 5. 只保留 SurveyDB 声明的字段，缺失字段自动给 None
        return SurveyDB(**row)

    except pymysql.err.IntegrityError as e:
        conn.rollback()
        if "Duplicate entry" in str(e) and "phone" in str(e):
            raise HTTPException(status_code=400, detail="手机号已存在")
        raise HTTPException(status_code=400, detail="数据重复或违反完整性约束")

    except Exception as e:
        conn.rollback()
        # 简洁错误信息，不再打印完整堆栈
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {type(e).__name__}")


@router.put("/update/{survey_id}", response_model=dict)
async def update_survey(survey_id: str, survey: SurveyCreate,
                        conn: pymysql.connections.Connection = Depends(get_db_dep)):
    cursor = conn.cursor()
    try:
        # 检查记录是否存在
        cursor.execute("SELECT id FROM surveys WHERE id = %s", (survey_id,))
        if not cursor.fetchone():
            # 只保留警告级别的日志，移除调试信息
            raise HTTPException(status_code=404, detail="记录未找到")

        # 准备数据 - 使用别名获取数据库字段名
        survey_data = survey.dict(by_alias=True)
        survey_data["submit_time"] = datetime.now().isoformat()

        # 处理JSON字段
        json_fields = [
            "incomeSources", "familyMembers",
            "house_certificate_imgs", "forest_certificate_imgs",
            "farmland_certificate_imgs", "id_front_imgs", "id_back_imgs"
        ]
        for field in json_fields:
            try:
                if survey_data.get(field) is not None:
                    survey_data[field] = json.dumps(survey_data[field], ensure_ascii=False)
                else:
                    survey_data[field] = json.dumps([])
            except Exception as e:
                # 移除详细的错误日志
                raise HTTPException(status_code=400, detail=f"JSON序列化失败: {field}")

        # 构建更新语句
        updates = ", ".join([f"{key} = %s" for key in survey_data])
        query = f"UPDATE surveys SET {updates} WHERE id = %s"

        # 执行更新（移除了调试日志）
        cursor.execute(query, list(survey_data.values()) + [survey_id])
        if cursor.rowcount == 0:
            raise HTTPException(status_code=500, detail="更新失败，未影响任何记录")

        conn.commit()
        return {"success": True, "message": "记录已更新"}

    except pymysql.err.DataError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"数据格式错误")
    except pymysql.err.IntegrityError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"数据冲突（如手机号或身份证号重复）")
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"服务器错误")


@router.get("/check-number", response_model=dict)
async def check_householder_id_number(
    householderIdNumber: str = Query(...),
    conn: pymysql.connections.Connection = Depends(get_db_dep)
):
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM surveys WHERE householderIdNumber = %s",
            (householderIdNumber,)           # 用参数化查询
        )
        result = cursor.fetchone()

        if result:
            return {"exists": True, "id": result["id"]}
        return {"exists": False}


# 图片上传配置
UPLOAD_DIR = "uploads"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
os.makedirs(UPLOAD_DIR, exist_ok=True)


async def save_upload_file(file: UploadFile, householderIdNumber: str, img_type: str, index: int):
    """保存上传的文件"""
    # 读取文件内容检查大小
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过5MB限制")

    # 重置文件指针
    await file.seek(0)

    # 检查文件扩展名
    ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="不支持的文件格式，请上传 PNG、JPG、JPEG 或 GIF 格式")

    # 生成文件名: 手机号_类型_时间戳_序号.扩展名
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    filename = f"{householderIdNumber}_{img_type}_{timestamp}_{index}.{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    # 保存文件
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    return {
        "filename": filename,
        "url": f"/uploads/{filename}",
        "original_name": file.filename,
        "upload_time": datetime.now().isoformat(),
        "size": len(content)
    }


@router.post("/upload-images")
async def upload_images(
        householderIdNumber: str = Form(...),
        img_type: str = Form(...),
        files: List[UploadFile] = File(...)
):
    """上传图片接口"""
    try:
        if not householderIdNumber:
            raise HTTPException(status_code=400, detail="手机号不能为空")

        uploaded_files = []

        for index, file in enumerate(files[:5]):  # 最多5张
            if index >= 5:
                break

            file_info = await save_upload_file(file, householderIdNumber, img_type, index)
            uploaded_files.append(file_info)

        return JSONResponse({
            "success": True,
            "message": f"成功上传 {len(uploaded_files)} 张图片",
            "data": uploaded_files
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")