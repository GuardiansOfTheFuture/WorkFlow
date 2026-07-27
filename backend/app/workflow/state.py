"""
LangGraph 工作流状态定义
所有节点共享的状态结构
"""

from typing import TypedDict, Annotated, Optional
import operator


class SceneState(TypedDict):
    """工作流状态 - 所有节点共享"""

    # 用户输入
    user_input: str
    user_id: str
    conversation_id: str
    conversation_context: Optional[dict]
    selected_object: Optional[str]
    client_model_data: Optional[dict]
    generation_mode: str

    # 节点输出（累积，不覆盖）
    node_outputs: Annotated[list[dict], operator.add]

    # 意图解析结果
    intent: Optional[dict]
    # 示例: {"object": "哆啦A梦", "type": "character", "style": "3D卡通"}

    # 模型规划结果
    model_plan: Optional[dict]
    # 示例: {"method": "parametric", "parts": ["head", "body", "arm"], "scale": {...}}

    # 生成的模型数据
    model_data: Optional[dict]
    # 示例: {"type": "scene", "objects": [...]}

    # 材质配置
    materials: Optional[dict]
    # 示例: {"body": {"color": "#0097E6"}, "belly": {"color": "#FFFFFF"}}

    # 场景配置
    scene_config: Optional[dict]
    # 示例: {"camera": {...}, "lighting": {...}, "background": "#F5F5F5"}

    # DIY 参数
    diy_params: Optional[list]
    # 示例: [{"name": "颜色", "type": "color", "default": "#0097E6"}, ...]

    # 执行日志
    execution_log: Annotated[list[dict], operator.add]
