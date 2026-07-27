"""
工作流执行器
管理工作流的执行生命周期
"""

import uuid
import time
import asyncio
from datetime import datetime

from app.workflow.graph import workflow
from app.workflow.state import SceneState
from app.config import config
from app.memory.conversation import conversation_store


async def execute_workflow(
    user_input: str,
    user_id: str = "default",
    conversation_id: str | None = None,
    client_model_data: dict | None = None,
    selected_object: str | None = None,
    generation_mode: str = "draft",
) -> dict:
    """
    执行工作流

    Args:
        user_input: 用户输入的自然语言描述
        user_id: 用户 ID

    Returns:
        执行结果，包含模型数据和元信息
    """
    workflow_id = str(uuid.uuid4())[:8]
    conversation_id = conversation_id or str(uuid.uuid4())
    start_time = time.time()
    previous_conversation = conversation_store.get(conversation_id)
    client_model_data = client_model_data or (previous_conversation or {}).get("model_data")
    conversation_context = conversation_store.compact_context(
        previous_conversation, client_model_data, selected_object
    )

    # 构建初始状态
    initial_state: SceneState = {
        "user_input": user_input,
        "user_id": user_id,
        "conversation_id": conversation_id,
        "conversation_context": conversation_context,
        "selected_object": selected_object,
        "client_model_data": client_model_data,
        "generation_mode": generation_mode,
        "node_outputs": [],
        "intent": None,
        "model_plan": None,
        "model_data": None,
        "materials": None,
        "scene_config": None,
        "diy_params": None,
        "execution_log": [{
            "workflow_id": workflow_id,
            "event": "start",
            "timestamp": datetime.now().isoformat(),
        }],
    }

    try:
        # 执行工作流（带超时控制）
        timeout = config.workflow.max_execution_time
        result = await asyncio.wait_for(
            workflow.ainvoke(initial_state),
            timeout=timeout,
        )

        elapsed = time.time() - start_time

        payload = {
            "success": True,
            "workflow_id": workflow_id,
            "conversation_id": conversation_id,
            "model_data": result.get("model_data"),
            "materials": result.get("materials"),
            "scene_config": result.get("scene_config"),
            "diy_params": result.get("diy_params"),
            "intent": result.get("intent"),
            "elapsed_seconds": round(elapsed, 2),
        }
        snapshot = conversation_store.save_turn(
            conversation_id, user_id, user_input, payload, client_model_data, selected_object
        )
        payload["revision"] = snapshot["revision"]
        return payload

    except asyncio.TimeoutError:
        elapsed = time.time() - start_time
        return {
            "success": False,
            "workflow_id": workflow_id,
            "error": f"工作流执行超时（{timeout}秒）",
            "elapsed_seconds": round(elapsed, 2),
        }

    except Exception as e:
        elapsed = time.time() - start_time
        return {
            "success": False,
            "workflow_id": workflow_id,
            "error": str(e),
            "elapsed_seconds": round(elapsed, 2),
        }
