"""
3D 生成 API
一句话生成 3D 模型
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.workflow.executor import execute_workflow
from app.memory.conversation import conversation_store

router = APIRouter()


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """恢复连续创作会话的最新项目快照。"""
    if len(conversation_id) > 100 or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for ch in conversation_id):
        raise HTTPException(status_code=400, detail="无效的会话 ID")
    snapshot = conversation_store.get(conversation_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="会话不存在")
    return snapshot


class GenerateRequest(BaseModel):
    """生成请求"""
    prompt: str = Field(..., min_length=1, max_length=500, description="用户输入的自然语言描述")
    user_id: str = Field(default="default", description="用户 ID")
    conversation_id: str | None = Field(default=None, max_length=100, description="连续创作会话 ID")
    client_model_data: dict | None = Field(default=None, description="前端当前模型快照")
    selected_object: str | None = Field(default=None, max_length=100, description="当前选中对象")
    generation_mode: str = Field(default="draft", pattern="^(draft|studio)$", description="草模或高保真资产")


class GenerateResponse(BaseModel):
    """生成响应"""
    success: bool
    workflow_id: str = None
    conversation_id: str = None
    revision: int = 0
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
        conversation_id=request.conversation_id,
        client_model_data=request.client_model_data,
        selected_object=request.selected_object,
        generation_mode=request.generation_mode,
    )

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "生成失败"))

    return GenerateResponse(
        success=True,
        workflow_id=result["workflow_id"],
        conversation_id=result["conversation_id"],
        revision=result.get("revision", 0),
        model_data=result["model_data"],
        materials=result["materials"],
        scene_config=result["scene_config"],
        diy_params=result["diy_params"],
        intent=result["intent"],
        elapsed_seconds=result["elapsed_seconds"],
        message=f"已根据 '{request.prompt}' 生成 3D 模型",
    )
