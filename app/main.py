# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes.survey import router as survey_router
from .routes.auth import router as auth_router
from .models.survey import create_survey_table
from .models.operator import create_operator_table
from .db import get_db
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv
from app.routes import admin
import logging


load_dotenv()

app = FastAPI(
    title="社区基础信息调查表API",
    description="湖北大别山国家级自然保护区罗田片区社区基础信息调查表提交接口",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.on_event("startup")
def startup():
    with get_db() as conn:
        create_survey_table(conn)
        create_operator_table(conn)

app.include_router(survey_router)
app.include_router(auth_router)
app.include_router(admin.router)



@app.get("/")
async def health_check():
    return {"status": "healthy", "message": "调查表API服务运行正常"}

import logging, traceback
from fastapi import Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.DEBUG)

@app.exception_handler(Exception)
async def catch_all(request: Request, exc: Exception):
    logging.error("Unhandled exception", exc_info=True)
    traceback.print_exception(type(exc), exc, exc.__traceback__)
    return JSONResponse(status_code=500, content={"detail": str(exc)})

