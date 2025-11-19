#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cd /www/wwwroot/your-domain
python3 export_survey_csv_with_fix.py
输出：exports/survey_fixed_<时间>.csv
"""

import os
import re
import pymysql
import csv
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# ========== 配置 ==========
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "2248962829",
    "db": "survey_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}
UPLOAD_DIR = Path(r"D:\Python-project\uploads")
BASE_IMG_URL = "https://ltdcadm.shuzi.net.cn/uploads"
OUTPUT_DIR = Path(__file__).with_name("exports")
OUTPUT_DIR.mkdir(exist_ok=True)

# 正则：身份证号_类型_时间戳_序号.后缀  （宽松匹配）
PAT = re.compile(
    r"(?P<idnum>\d{17}[\dXx])_(?P<type>house_certificate|farmland_certificate|forest_certificate|id_front|id_back)_(?P<ts>\d{14})_(?P<idx>\d+)\.(?P<ext>\w+)",
    re.I
)

# 类型 -> 数据库字段
TYPE_2_FIELD = {
    "house_certificate": "house_certificate_imgs",
    "farmland_certificate": "farmland_certificate_imgs",
    "forest_certificate": "forest_certificate_imgs",
    "id_front": "id_front_imgs",
    "id_back": "id_back_imgs",
}

# ========== 第一步：扫描文件 ==========
def scan_files():
    """返回 dict：  (survey_id, field) -> [url, ...]"""
    mapping = defaultdict(list)
    for file in UPLOAD_DIR.iterdir():
        if not file.is_file():
            continue
        m = PAT.search(file.name)
        if not m:
            continue
        idnum = m.group("idnum")
        img_type = m.group("type").lower()
        field = TYPE_2_FIELD.get(img_type)
        if field:
            url = f"{BASE_IMG_URL}/{file.name}"
            # 先按身份证号存，后面再关联 survey.id
            mapping[(idnum, field)].append(url)
    return mapping

# ========== 第二步：数据库 id <-> 身份证号 ==========
def fetch_id_map(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, householderIdNumber FROM surveys")
        return {row["householderIdNumber"]: row["id"] for row in cur.fetchall()}

# ========== 第三步：写 CSV ==========
def write_csv(mapping, id_map):
    csv_file = OUTPUT_DIR / f"survey_fixed_{datetime.now():%Y%m%d_%H%M%S}.csv"
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM surveys ORDER BY submit_time DESC")
            rows = cur.fetchall()
            if not rows:
                print("暂无数据")
                return

            with csv_file.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                # 中文表头
                headers = [FIELD_ZH.get(k, k) for k in rows[0].keys()]
                writer.writerow(headers)

                for row in rows:
                    idnum = row["householderIdNumber"]
                    out = []
                    for field, val in row.items():
                        if field in TYPE_2_FIELD.values():
                            # 用映射补链接
                            urls = mapping.get((idnum, field), [])
                            val = ", ".join(urls)
                        elif field == "hasOtherHouse":
                            val = "是" if val else "否"
                        else:
                            val = str(val) if val is not None else ""
                        out.append(val)
                    writer.writerow(out)

            print("修复完成：", csv_file.absolute())
    finally:
        conn.close()

# ========== 中文字段对照 ==========
FIELD_ZH = {
    "id": "编号",
    "householder": "户主姓名",
    "householderIdNumber": "户主身份证号",
    "householderRegion": "房屋所在区域",
    "town": "镇",
    "village": "村",
    "group_name": "组",
    "isLowIncome": "是否低保",
    "phone": "户主电话",
    "investigator": "调查员",
    "date": "调查日期",
    "totalIncome": "总收入（元）",
    "incomeSources": "收入来源",
    "familyMembers": "家庭成员",
    "houseCertificate": "房屋证书编号",
    "houseArea": "房屋面积（㎡）",
    "attachmentArea": "附属物面积（㎡）",
    "landContractYears": "土地承包年限",
    "forestCertificate": "山林权证编号",
    "forestArea": "山林面积（亩）",
    "forestRegion": "山林所在区域",
    "underforestCrops": "林下作物",
    "farmlandCertificate": "农田证书编号",
    "farmlandArea": "农田面积（亩）",
    "farmlandRegion": "耕地所在区域",
    "farmlandCrops": "农田作物种类及面积",
    "hasOtherHouse": "是否有其他房屋",
    "otherHouseArea": "其他房屋面积",
    "otherHouseLocation": "其他房屋位置",
    "suggestions": "其他建议",
    "location": "定位坐标",
    "locationManual": "位置（手写）",
    "signature": "电子签名",
    "submit_time": "提交时间",
    "house_certificate_imgs": "房屋证书图片",
    "forest_certificate_imgs": "山林证书图片",
    "farmland_certificate_imgs": "农田证书图片",
    "id_front_imgs": "身份证正面",
    "id_back_imgs": "身份证背面",
}

# ========== 主入口 ==========
def main():
    print("正在扫描图片...")
    file_map = scan_files()
    print("共匹配到 {} 组图片".format(len(file_map)))
    print("正在关联数据库...")
    conn = pymysql.connect(**DB_CONFIG)
    try:
        id_map = fetch_id_map(conn)
    finally:
        conn.close()
    print("正在写入 CSV...")
    write_csv(file_map, id_map)
    print("全部完成！")

if __name__ == "__main__":
    main()