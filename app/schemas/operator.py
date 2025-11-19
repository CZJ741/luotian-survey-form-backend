# app/schemas/operator.py
from pydantic import BaseModel
from datetime import datetime

class OperatorLogin(BaseModel):
    phone: str
    password: str

    class Config:
        schema_extra = {
            "example": {
                "phone": "13812345678",
                "password": "password123"
            }
        }

class OperatorResponse(BaseModel):
    phone: str

    class Config:
        schema_extra = {
            "example": {
                "phone": "13812345678"
            }
        }

class OperatorCreate(BaseModel):
    phone: str
    password: str
    is_active: bool = True
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()

    class Config:
        schema_extra = {
            "example": {
                "phone": "13812345678",
                "password": "password123",
                "is_active": True,
                "created_at": "2025-08-18T10:29:00",
                "updated_at": "2025-08-18T10:29:00"
            }
        }