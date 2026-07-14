"""
健康检查 & 模型信息 API
"""

from fastapi import APIRouter
from app.agents.llm_client import get_model_info

router = APIRouter()


@router.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "3dforge",
        "version": "0.1.0",
    }


@router.get("/model-info")
async def model_info():
    """获取当前使用的模型信息"""
    return get_model_info()
