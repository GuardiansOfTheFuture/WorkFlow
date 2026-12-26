"""
3D 生成 API
一句话生成 3D 模型
"""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)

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
    user_id: str = Field(default="default", min_length=1, max_length=100, description="用户 ID")
    conversation_id: str | None = Field(
        default=None, max_length=100, pattern=r"^[A-Za-z0-9_-]+$",
        description="连续创作会话 ID（与查询接口同一规则）",
    )
    client_model_data: dict | None = Field(default=None, description="前端当前模型快照")
    selected_object: str | None = Field(default=None, max_length=100, description="当前选中对象")
    generation_mode: str = Field(default="draft", pattern="^(draft|studio)$", description="草模或高保真资产")

    @field_validator("prompt", "user_id", mode="before")
    @classmethod
    def _strip_and_require_text(cls, value):
        # 空白 prompt 此前能过 min_length=1，白白跑一遍生成工作流
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("不能为空，请输入要生成的内容")
        return value


class GenerateResponse(BaseModel):
    """生成响应"""
    success: bool
    workflow_id: str | None = None
    conversation_id: str | None = None
    revision: int = 0
    model_data: dict | None = None
    materials: dict | None = None
    scene_config: dict | None = None
    diy_params: list | None = None
    intent: dict | None = None
    elapsed_seconds: float | None = None
    message: str = ""


@router.post("/generate", response_model=GenerateResponse)
async def generate_3d_model(request: GenerateRequest):
    """
    一句话生成 3D 模型

    接收用户的自然语言描述，通过 AI 工作流生成 3D 模型数据。

    工作流：意图解析 → 模型规划 → 模型生成 → 材质设置 → 场景组装
    """
    try:
        result = await execute_workflow(
            user_input=request.prompt,
            user_id=request.user_id,
            conversation_id=request.conversation_id,
            client_model_data=request.client_model_data,
            selected_object=request.selected_object,
            generation_mode=request.generation_mode,
        )
    except Exception:
        # 内部异常细节只进日志，客户端拿到人话提示而不是裸 500 栈
        logger.exception("3D 生成工作流异常 prompt=%r", request.prompt)
        raise HTTPException(
            status_code=500,
            detail="生成失败，服务内部出错，请稍后重试；若持续失败请检查后端日志与模型配置",
        )

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error") or "生成失败，请换个描述重试")

    return GenerateResponse(
        success=True,
        workflow_id=result.get("workflow_id"),
        conversation_id=result.get("conversation_id"),
        revision=result.get("revision", 0),
        model_data=result.get("model_data"),
        materials=result.get("materials"),
        scene_config=result.get("scene_config"),
        diy_params=result.get("diy_params"),
        intent=result.get("intent"),
        elapsed_seconds=result.get("elapsed_seconds"),
        message=f"已根据 '{request.prompt}' 生成 3D 模型",
    )
