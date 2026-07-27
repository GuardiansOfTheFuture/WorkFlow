"""
意图解析 Agent + 模型规划 合并版
集成知识图谱：先查图谱获取参考，再用 LLM 精化
"""

from datetime import datetime

from app.agents.llm_client import llm_json
from knowledge.graph_engine import get_knowledge_graph
from app.memory.context_edit import apply_contextual_edit

# 合并 Prompt：一次调用完成意图解析 + 模型规划
COMBINED_PROMPT = """你是参数化 3D 建模规划器。分析需求并返回严格 JSON，不要 Markdown。

用户输入: {user_input}

当前项目上下文（仅在用户要求修改已有模型时使用；不要重建与之无关的对象）：
{conversation_context}

分类只能是 character / vehicle / building / food / scene / object / data_viz。
可直接规划基础几何体 objects。每个对象必须包含唯一 name、type、position、color；
type 只能是 sphere/ellipsoid/capsule/cylinder/cone/box/torus/lathe；尺寸范围 0.01~5；
position 每轴范围 -5~5，rotation 使用弧度。模型底部应接近 y=0，部件不能全部重叠。

返回严格 JSON（不要其他文字）:
{{
    "object": "对象名称",
    "type": "上述分类之一",
    "style": "3D卡通 / 写实 / 像素风 / 极简",
    "color_hint": "hex颜色 或 null",
    "features": ["特征列表"],
    "complexity": "simple / medium / complex",
    "parts": ["语义部件名"],
    "color_scheme": {{"主色": "#hex", "辅色": "#hex", "强调色": "#hex"}},
    "objects": [
      {{"name":"唯一英文名", "type":"box", "position":[0,0.5,0],
        "rotation":[0,0,0], "width":1, "height":1, "depth":1, "color":"#3366CC"}}
    ]
}}"""


async def parse_intent(state: dict) -> dict:
    """
    意图解析节点

    策略：知识图谱 → LLM 精化 → 规则兜底
    """
    user_input = state["user_input"]
    conversation_context = state.get("conversation_context", {})

    edited_model = apply_contextual_edit(
        user_input,
        state.get("client_model_data") or conversation_context.get("current_model"),
        state.get("selected_object") or conversation_context.get("selected_object"),
    )
    if edited_model:
        previous_intent = conversation_context.get("previous_intent") or {}
        intent = {
            "object": edited_model.get("metadata", {}).get("object_name", "当前模型"),
            "type": previous_intent.get("type", "object"),
            "style": edited_model.get("metadata", {}).get("style", "3D卡通"),
            "color_hint": None,
            "features": ["连续编辑"],
            "complexity": "medium",
        }
        return {
            "intent": intent,
            "model_plan": {
                "method": "contextual_edit",
                "parts": [],
                "objects": edited_model.get("objects", []),
                "object_name": intent["object"],
                "style": intent["style"],
                "color_scheme": {},
            },
            "execution_log": [{
                "node": "intent_parser", "timestamp": datetime.now().isoformat(), "source": "contextual_edit",
            }],
        }

    # ========== Step 1: 知识图谱检索 ==========
    kg = get_knowledge_graph()
    kg_result = kg.infer_parts(user_input)

    kg_parts = kg_result.get("parts", [])
    kg_colors = kg_result.get("colors", [])
    kg_main = kg_result.get("main_object")
    kg_category = kg_result.get("category")
    kg_keywords = kg_result.get("keywords", [])

    # ========== Step 2: LLM 精化（如果有 API Key）==========
    # 将知识图谱结果注入 Prompt，让 LLM 在此基础上优化
    kg_context = ""
    if kg_main:
        kg_context = f"\n知识图谱已识别：主体对象=\"{kg_main}\"，参考部件={kg_parts[:8]}，参考颜色={kg_colors}"

    prompt = COMBINED_PROMPT.format(
        user_input=user_input,
        conversation_context=_format_context(conversation_context),
    ) + kg_context
    result = await llm_json(prompt, temperature=0.1)

    if result and "object" in result:
        # LLM 成功：合并 LLM 结果 + 知识图谱结果
        llm_parts = result.get("parts", [])
        llm_colors = result.get("color_scheme", {})

        # 合并策略：知识图谱优先（更准确），LLM 补充
        if kg_parts:
            # 知识图谱有结果时，以知识图谱为主
            merged_parts = kg_parts.copy()
            # LLM 补充知识图谱没有的部件
            for p in llm_parts:
                if p not in merged_parts:
                    merged_parts.append(p)
        else:
            merged_parts = llm_parts if llm_parts else ["main_body"]

        inferred_type = _validate_type(result.get("type"), kg_category)
        intent = {
            "object": result.get("object", kg_main or user_input[:20]),
            "type": inferred_type,
            "style": result.get("style", "3D卡通"),
            "color_hint": result.get("color_hint") or (kg_colors[0] if kg_colors else None),
            "features": result.get("features", []),
            "complexity": result.get("complexity", "simple"),
        }
        model_plan = {
            "method": "parametric",
            "parts": merged_parts,
            "proportions": {"head_size": 0.35, "body_height": 0.4},
            "color_scheme": llm_colors or {"主色": kg_colors[0] if kg_colors else "#0097E6"},
            "object_name": intent["object"],
            "style": intent["style"],
            "color_hint": intent["color_hint"],
            "complexity": intent["complexity"],
            "objects": result.get("objects", []),
        }
        source = "llm+kg"
    else:
        # LLM 失败：纯知识图谱 + 规则
        intent = _rule_based_parse(user_input)
        intent["object"] = kg_main or intent["object"]
        intent["type"] = _validate_type(kg_category, intent["type"])

        model_plan = {
            "method": "parametric",
            "parts": kg_parts if kg_parts else _template_plan(intent).get("parts", ["main_body"]),
            "proportions": {"head_size": 0.35, "body_height": 0.4},
            "color_scheme": {"主色": kg_colors[0] if kg_colors else "#0097E6"},
            "object_name": intent["object"],
            "style": intent["style"],
            "color_hint": kg_colors[0] if kg_colors else intent.get("color_hint"),
            "complexity": intent["complexity"],
        }
        source = "kg+rule"

    return {
        "intent": intent,
        "model_plan": model_plan,
        "execution_log": [{
            "node": "intent_parser",
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "kg_main": kg_main,
            "kg_parts_count": len(kg_parts),
        }],
    }


def _format_context(context: dict) -> str:
    if not context:
        return "无：这是一次新建模型请求。"
    model = context.get("current_model") or {}
    return (
        f"版本={context.get('revision', 0)}；对象={model.get('object_name')}；"
        f"选中部件={context.get('selected_object')}；部件={model.get('parts', [])}；"
        f"最近请求={context.get('recent_messages', [])[-2:]}"
    )


async def plan_model(state: dict) -> dict:
    """
    模型规划节点（跳过，已在意图解析中完成）
    """
    # 直接返回，不调用 LLM
    return {
        "execution_log": [{
            "node": "model_planner",
            "timestamp": datetime.now().isoformat(),
            "source": "skipped_merged_in_intent",
        }],
    }


def _validate_type(t: str | None, fallback: str | None = None) -> str:
    valid = {"character", "animal", "vehicle", "building", "food", "scene", "object", "data_viz"}
    value = t if t in valid else fallback
    if value == "animal":
        return "character"
    return value if value in valid else "object"


def _rule_based_parse(user_input: str) -> dict:
    lower = user_input.lower()
    obj_type = "object"
    if any(k in lower for k in ["人", "角色", "卡通", "机器人", "小人"]):
        obj_type = "character"
    elif any(k in lower for k in ["车", "飞机", "火箭", "轮船", "自行车"]):
        obj_type = "vehicle"
    elif any(k in lower for k in ["房", "楼", "塔", "建筑", "城堡"]):
        obj_type = "building"
    elif any(k in lower for k in ["蛋糕", "披萨", "面包", "食物"]):
        obj_type = "food"
    elif any(k in lower for k in ["场景", "环境", "世界"]):
        obj_type = "scene"

    style = "3D卡通"
    if any(k in lower for k in ["写实", "真实"]):
        style = "写实"
    elif any(k in lower for k in ["像素"]):
        style = "像素风"

    color = None
    for name, hex_val in {"红": "#FF0000", "蓝": "#0097E6", "绿": "#00E676", "黄": "#FFD600", "粉": "#FF4081"}.items():
        if name in lower:
            color = hex_val
            break

    features = []
    for kw, feat in {"翅膀": "翅膀", "尾巴": "尾巴", "帽子": "帽子", "铃铛": "铃铛"}.items():
        if kw in lower:
            features.append(feat)

    return {"object": user_input[:20], "type": obj_type, "style": style, "color_hint": color, "features": features, "complexity": "simple"}


def _template_plan(intent: dict) -> dict:
    obj_type = intent.get("type", "object")
    parts = {
        "character": ["head", "body", "left_arm", "right_arm", "left_leg", "right_leg"],
        "object": ["main_body"],
        "scene": ["ground"],
        "data_viz": ["base"],
        "vehicle": ["chassis", "cabin", "hood", "trunk", "wheel", "headlight", "taillight"],
        "building": ["foundation", "wall", "roof", "door", "window_box"],
        "food": ["cake_layer", "frosting", "candle", "cherry_top"],
    }.get(obj_type, ["main_body"])

    for feat in intent.get("features", []):
        mapping = {"翅膀": ["left_wing", "right_wing"], "尾巴": ["tail"], "帽子": ["hat"], "铃铛": ["bell"]}
        if feat in mapping:
            parts.extend(mapping[feat])

    return {
        "method": "parametric",
        "parts": parts,
        "proportions": {"head_size": 0.35, "body_height": 0.4},
        "color_scheme": {},
        "object_name": intent.get("object", "unknown"),
        "style": intent.get("style", "3D卡通"),
        "color_hint": intent.get("color_hint"),
        "complexity": intent.get("complexity", "simple"),
    }
