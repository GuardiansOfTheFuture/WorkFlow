"""
意图解析 Agent + 模型规划 合并版
集成知识图谱：先查图谱获取参考，再用 LLM 精化
"""

from datetime import datetime

from app.agents.llm_client import llm_json
from knowledge.graph_engine import get_knowledge_graph

# 合并 Prompt：一次调用完成意图解析 + 模型规划
COMBINED_PROMPT = """分析用户的 3D 需求并规划建模方案，返回 JSON。

用户输入: {user_input}

可用部件：
- 身体: head(球), body(球), left_arm(柱), right_arm(柱), left_leg(柱), right_leg(柱)
- 面部: left_eye(球), right_eye(球), nose(球)
- 配件: bell(球), hat(柱), tail(球), left_wing(盒), right_wing(盒), glasses(环), whiskers(柱)
- 场景: ground(盒), base(盒)
- 通用: main_body(球)

返回严格 JSON（不要其他文字）:
{{
    "object": "对象名称",
    "type": "character / object / scene / data_viz",
    "style": "3D卡通 / 写实 / 像素风 / 极简",
    "color_hint": "hex颜色 或 null",
    "features": ["特征列表"],
    "complexity": "simple / medium / complex",
    "parts": ["部件1", "部件2"],
    "color_scheme": {{"主色": "#hex", "辅色": "#hex"}}
}}"""


async def parse_intent(state: dict) -> dict:
    """
    意图解析节点

    策略：知识图谱 → LLM 精化 → 规则兜底
    """
    user_input = state["user_input"]

    # ========== Step 1: 知识图谱检索 ==========
    kg = get_knowledge_graph()
    kg_result = kg.infer_parts(user_input)

    kg_parts = kg_result.get("parts", [])
    kg_colors = kg_result.get("colors", [])
    kg_main = kg_result.get("main_object")
    kg_keywords = kg_result.get("keywords", [])

    # ========== Step 2: LLM 精化（如果有 API Key）==========
    # 将知识图谱结果注入 Prompt，让 LLM 在此基础上优化
    kg_context = ""
    if kg_main:
        kg_context = f"\n知识图谱已识别：主体对象=\"{kg_main}\"，参考部件={kg_parts[:8]}，参考颜色={kg_colors}"

    prompt = COMBINED_PROMPT.replace("{user_input}", user_input) + kg_context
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

        intent = {
            "object": result.get("object", kg_main or user_input[:20]),
            "type": _validate_type(result.get("type", "object")),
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
        }
        source = "llm+kg"
    else:
        # LLM 失败：纯知识图谱 + 规则
        intent = _rule_based_parse(user_input)
        intent["object"] = kg_main or intent["object"]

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


def _validate_type(t: str) -> str:
    valid = ["character", "object", "scene", "data_viz"]
    return t if t in valid else "object"


def _rule_based_parse(user_input: str) -> dict:
    lower = user_input.lower()
    obj_type = "object"
    if any(k in lower for k in ["人", "角色", "卡通", "机器人", "小人"]):
        obj_type = "character"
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
