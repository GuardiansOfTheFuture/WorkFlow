"""
模型规划 Agent
根据意图信息决定建模方案和部件拆分
优先使用 LLM，无 API Key 时降级到模板匹配
"""

from datetime import datetime

from app.agents.llm_client import llm_json

# 可用部件清单（告知 LLM 有哪些部件可用）
AVAILABLE_PARTS = """
可用的 3D 部件：
- 身体: head(球), body(球), left_arm(柱), right_arm(柱), left_leg(柱), right_leg(柱)
- 面部: left_eye(球), right_eye(球), nose(球)
- 配件: bell(球), hat(柱), tail(球), left_wing(盒), right_wing(盒), glasses(环), whiskers(柱)
- 场景: ground(盒), base(盒)
- 通用: main_body(球)
"""

PLANNER_PROMPT = """你是一个 3D 建模专家。根据用户意图，规划 3D 模型的部件组成。

{available_parts}

用户意图:
- 对象: {object_name}
- 类型: {obj_type}
- 风格: {style}
- 颜色: {color_hint}
- 特征: {features}
- 复杂度: {complexity}

请规划建模方案，返回 JSON（严格格式，不要其他文字）:
{{
    "method": "parametric",
    "parts": ["部件1", "部件2", ...],
    "proportions": {{
        "head_size": 0.35,
        "body_height": 0.4
    }},
    "color_scheme": {{
        "主色": "#hex",
        "辅色": "#hex",
        "强调色": "#hex"
    }}
}}

注意：
1. parts 只能使用上面列出的部件名
2. 根据对象类型和特征选择合适的部件
3. character 类型至少包含 head + body
4. color_scheme 根据对象特点和用户颜色偏好配色"""


# 模板方案（兜底用）
MODEL_TEMPLATES = {
    "character": {
        "method": "parametric",
        "base_parts": ["head", "body"],
        "optional_parts": ["left_arm", "right_arm", "left_leg", "right_leg"],
    },
    "object": {"method": "parametric", "base_parts": ["main_body"], "optional_parts": []},
    "scene": {"method": "parametric", "base_parts": ["ground"], "optional_parts": []},
    "data_viz": {"method": "parametric", "base_parts": ["base"], "optional_parts": []},
}

FEATURE_TO_PARTS = {
    "大眼睛": ["left_eye", "right_eye"],
    "红鼻子": ["nose"],
    "铃铛": ["bell"],
    "翅膀": ["left_wing", "right_wing"],
    "尾巴": ["tail"],
    "帽子": ["hat"],
    "眼镜": ["glasses"],
    "胡子": ["whiskers"],
}


async def plan_model(state: dict) -> dict:
    """
    模型规划节点

    优先使用 LLM 规划，失败时降级到模板匹配
    """
    intent = state.get("intent", {})

    # 尝试 LLM 规划
    prompt = PLANNER_PROMPT.format(
        available_parts=AVAILABLE_PARTS,
        object_name=intent.get("object", "未知"),
        obj_type=intent.get("type", "object"),
        style=intent.get("style", "3D卡通"),
        color_hint=intent.get("color_hint", "无"),
        features=", ".join(intent.get("features", [])) or "无",
        complexity=intent.get("complexity", "simple"),
    )
    plan = llm_json(prompt, temperature=0.3)

    if plan and "parts" in plan:
        # LLM 成功，校验部件名
        plan = _validate_plan(plan, intent)
        source = "llm"
    else:
        # LLM 失败，降级到模板
        plan = _template_based_plan(intent)
        source = "template_fallback"

    return {
        "model_plan": plan,
        "execution_log": [{
            "node": "model_planner",
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "parts_count": len(plan.get("parts", [])),
        }],
    }


# 所有合法部件名
VALID_PARTS = {
    "head", "body", "left_arm", "right_arm", "left_leg", "right_leg",
    "left_eye", "right_eye", "nose", "bell", "hat", "tail",
    "left_wing", "right_wing", "glasses", "whiskers",
    "ground", "base", "main_body",
}


def _validate_plan(plan: dict, intent: dict) -> dict:
    """校验 LLM 返回的方案"""
    # 过滤非法部件名
    plan["parts"] = [p for p in plan.get("parts", []) if p in VALID_PARTS]

    # character 类型至少有 head + body
    if intent.get("type") == "character":
        for required in ["head", "body"]:
            if required not in plan["parts"]:
                plan["parts"].insert(0, required)

    # 补全缺失字段
    plan.setdefault("method", "parametric")
    plan.setdefault("proportions", {"head_size": 0.35, "body_height": 0.4})
    plan.setdefault("color_scheme", {})

    # 附加元信息
    plan["object_name"] = intent.get("object", "unknown")
    plan["style"] = intent.get("style", "3D卡通")
    plan["color_hint"] = intent.get("color_hint")
    plan["complexity"] = intent.get("complexity", "simple")

    return plan


def _template_based_plan(intent: dict) -> dict:
    """基于模板的规划（兜底方案）"""
    obj_type = intent.get("type", "object")
    template = MODEL_TEMPLATES.get(obj_type, MODEL_TEMPLATES["object"])

    parts = template["base_parts"] + template["optional_parts"]

    # 根据特征添加额外部件
    for feature in intent.get("features", []):
        if feature in FEATURE_TO_PARTS:
            parts.extend(FEATURE_TO_PARTS[feature])

    return {
        "method": template["method"],
        "parts": parts,
        "proportions": {"head_size": 0.35, "body_height": 0.4},
        "color_scheme": {},
        "object_name": intent.get("object", "unknown"),
        "style": intent.get("style", "3D卡通"),
        "color_hint": intent.get("color_hint"),
        "complexity": intent.get("complexity", "simple"),
    }
