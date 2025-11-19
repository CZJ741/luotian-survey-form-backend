# app/models/survey.py
from pydantic import BaseModel,Field
from typing import List, Optional,Union
from decimal import Decimal
import json
from datetime import date



class FamilyMember(BaseModel):
    name: str
    gender: str
    ethnicity: Optional[str] = None
    idNumber: str
    age: Optional[str] = None
    politicalStatus: Optional[str] = None
    education: Optional[str] = None
    workUnit: Optional[str] = None
    income: Optional[str] = None
    health: Optional[str] = None

class IncomeSource(BaseModel):
    planting: Optional[str] = None
    breeding: Optional[str] = None
    migrantWork: Optional[str] = None

class SurveyCreate(BaseModel):
    # 基本信息
    householder: str
    householderRegion: Optional[str] = None   # 住户区域
    locationManual:str
    town: str
    village: str
    group_name: str
    isLowIncome: str
    phone: str
    investigator: str
    date: str
    householderIdNumber: str = Field(..., alias='householderIdNumber')
    class Config:
        allow_population_by_field_name = True
    totalIncome: Decimal

    # 家庭经济情况
    incomeSources: IncomeSource
    familyMembers: List[FamilyMember]

    # 房屋信息
    houseCertificate: Optional[str] = None
    houseArea: Optional[Union[Decimal, str]] = None  # 允许字符串或Decimal
    attachmentArea: Optional[Union[Decimal, str]] = None  # 允许字符串或Decimal
    landContractYears: Optional[str] = None

    # 山林耕地
    forestCertificate: Optional[str] = None
    forestArea: Optional[str] = None
    underforestCrops: Optional[str] = None
    farmlandRegion: Optional[str] = None      # 耕地区域
    forestRegion: Optional[str] = None        # 山林区域
    farmlandCertificate: Optional[str] = None
    farmlandArea: Optional[str] = None
    farmlandCrops: Optional[str] = None

    # 其他住房
    hasOtherHouse: bool = False
    otherHouseArea: Optional[str] = None
    otherHouseLocation: Optional[str] = None

    # 其他信息
    suggestions: Optional[str] = None
    location: Optional[str] = None
    signature: str

    # 图片字段
    house_certificate_imgs: Optional[List[dict]] = None
    forest_certificate_imgs: Optional[List[dict]] = None
    farmland_certificate_imgs: Optional[List[dict]] = None
    id_front_imgs: Optional[List[dict]] = None
    id_back_imgs: Optional[List[dict]] = None

class SurveyDB(SurveyCreate):
    id: str  # MySQL ID
    class Config:          # ← 只加这两行
        extra = "allow"    # 允许任何额外字段

def create_survey_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS surveys (
            id VARCHAR(24) PRIMARY KEY,
            householder VARCHAR(100) NOT NULL,
            region VARCHAR(100) NOT NULL,
            town VARCHAR(100) NOT NULL,
            village VARCHAR(100) NOT NULL,
            group_name VARCHAR(100) NOT NULL,  
            isLowIncome VARCHAR(10) NOT NULL,
            phone VARCHAR(20) NOT NULL UNIQUE,
            investigator VARCHAR(100) NOT NULL,
            date VARCHAR(20) NOT NULL,
            totalIncome VARCHAR(20) NOT NULL,
            incomeSources TEXT,
            familyMembers TEXT,
            houseCertificate VARCHAR(100),
            houseArea VARCHAR(20),
            attachmentArea VARCHAR(20),
            landContractYears VARCHAR(10),
            forestCertificate VARCHAR(100),
            forestArea VARCHAR(20),
            underforestCrops VARCHAR(100),
            farmlandCertificate VARCHAR(100),
            farmlandArea VARCHAR(20),
            farmlandCrops VARCHAR(100),
            hasOtherHouse BOOLEAN DEFAULT FALSE,
            otherHouseArea VARCHAR(20),
            otherHouseLocation VARCHAR(100),
            suggestions TEXT,
            location VARCHAR(100),
            signature VARCHAR(100) NOT NULL,
            submit_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            house_certificate_imgs TEXT,
            forest_certificate_imgs TEXT,
            farmland_certificate_imgs TEXT,
            id_front_imgs TEXT,
            id_back_imgs TEXT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    conn.commit()