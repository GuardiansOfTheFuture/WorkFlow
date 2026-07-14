"""
3DForge - FastAPI 应用入口
AI 驱动的 3D 内容生成工作流平台
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import config
from app.api.generate import router as generate_router
from app.api.health import router as health_router

# 创建 FastAPI 应用
app = FastAPI(
    title=config.app_name,
    version=config.version,
    description="AI 驱动的 3D 内容生成工作流平台",
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health_router, tags=["健康检查"])
app.include_router(generate_router, prefix="/api", tags=["3D 生成"])


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": config.app_name,
        "version": config.version,
        "description": "AI 驱动的 3D 内容生成工作流平台",
        "docs": "/docs",
    }
