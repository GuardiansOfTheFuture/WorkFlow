"""
材质系统
为模型设置颜色和材质属性
"""

from datetime import datetime


# 默认材质属性
DEFAULT_MATERIAL = {
    "metalness": 0.1,
    "roughness": 0.8,
    "opacity": 1.0,
    "emissive": "#000000",
    "emissiveIntensity": 0,
}

# 风格材质预设
STYLE_PRESETS = {
    "3D卡通": {
        "metalness": 0.05,
        "roughness": 0.9,
        "opacity": 1.0,
    },
    "写实": {
        "metalness": 0.3,
        "roughness": 0.5,
        "opacity": 1.0,
    },
    "像素风": {
        "metalness": 0.0,
        "roughness": 1.0,
        "opacity": 1.0,
    },
    "极简": {
        "metalness": 0.1,
        "roughness": 0.7,
        "opacity": 1.0,
    },
}

# 部件特殊材质
PART_MATERIALS = {
    "bell": {"metalness": 0.6, "roughness": 0.3},  # 铃铛金属质感
    "left_eye": {"metalness": 0.0, "roughness": 0.2},  # 眼睛光滑
    "right_eye": {"metalness": 0.0, "roughness": 0.2},
    "nose": {"metalness": 0.1, "roughness": 0.5},
    "glasses": {"metalness": 0.4, "roughness": 0.3},
}


async def apply_material(state: dict) -> dict:
    """
    材质设置节点

    为模型的每个部件设置材质属性
    """
    model_data = state.get("model_data", {})
    model_plan = state.get("model_plan", {})
    style = model_plan.get("style", "3D卡通")

    # 获取风格预设
    style_preset = STYLE_PRESETS.get(style, STYLE_PRESETS["3D卡通"])

    materials = {}
    objects = model_data.get("objects", [])

    for obj in objects:
        part_name = obj["name"]
        part_color = obj.get("color", "#CCCCCC")

        # 合并材质：默认 + 风格预设 + 部件特殊
        material = {**DEFAULT_MATERIAL, **style_preset}
        if part_name in PART_MATERIALS:
            material.update(PART_MATERIALS[part_name])

        material["color"] = part_color
        materials[part_name] = material

    return {
        "materials": materials,
        "execution_log": [{
            "node": "material",
            "timestamp": datetime.now().isoformat(),
            "materials_count": len(materials),
            "style": style,
        }],
    }
