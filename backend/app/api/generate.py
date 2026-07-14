"""
3D 生成 API
一句话生成 3D 模型
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.workflow.executor import execute_workflow

router = APIRouter()


class GenerateRequest(BaseModel):
    """生成请求"""
    prompt: str = Field(..., min_length=1, max_length=500, description="用户输入的自然语言描述")
    user_id: str = Field(default="default", description="用户 ID")


class GenerateResponse(BaseModel):
    """生成响应"""
    success: bool
    workflow_id: str = None
    model_data: dict = None
    materials: dict = None
    scene_config: dict = None
    diy_params: list = None
    intent: dict = None
    elapsed_seconds: float = None
    message: str = ""


@router.post("/generate", response_model=GenerateResponse)
async def generate_3d_model(request: GenerateRequest):
    """
    一句话生成 3D 模型

    接收用户的自然语言描述，通过 AI 工作流生成 3D 模型数据。

    工作流：意图解析 → 模型规划 → 模型生成 → 材质设置 → 场景组装
    """
    result = await execute_workflow(
        user_input=request.prompt,
        user_id=request.user_id,
    )

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "生成失败"))

    return GenerateResponse(
        success=True,
        workflow_id=result["workflow_id"],
        model_data=result["model_data"],
        materials=result["materials"],
        scene_config=result["scene_config"],
        diy_params=result["diy_params"],
        intent=result["intent"],
        elapsed_seconds=result["elapsed_seconds"],
        message=f"已根据 '{request.prompt}' 生成 3D 模型",
    )
