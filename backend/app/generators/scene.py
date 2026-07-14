"""
场景组装器
配置灯光、背景、相机等场景元素
"""

from datetime import datetime


async def compose_scene(state: dict) -> dict:
    """
    场景组装节点

    配置 3D 场景的灯光、背景、相机等
    """
    model_data = state.get("model_data", {})
    materials = state.get("materials", {})

    # 将材质应用到模型对象
    objects = model_data.get("objects", [])
    for obj in objects:
        part_name = obj["name"]
        if part_name in materials:
            obj["material"] = materials[part_name]

    # 场景配置
    scene_config = {
        "camera": {
            "position": [0, 2, 5],
            "lookAt": [0, 0, 0],
            "fov": 50,
        },
        "lighting": {
            "ambient": {"color": "#FFFFFF", "intensity": 0.4},
            "directional": {
                "color": "#FFFFFF",
                "intensity": 0.8,
                "position": [5, 10, 5],
                "castShadow": True,
            },
        },
        "background": "#F5F5F5",
        "grid": {"visible": True, "size": 10, "divisions": 10},
    }

    # DIY 参数（可调参数）
    diy_params = [
        {"name": "背景颜色", "type": "color", "key": "background", "default": "#F5F5F5"},
    ]

    # 为每个对象添加可调参数
    for obj in objects:
        part_name = obj["name"]
        diy_params.extend([
            {
                "name": f"{part_name}_颜色",
                "type": "color",
                "key": f"objects.{part_name}.color",
                "default": obj.get("color", "#CCCCCC"),
            },
            {
                "name": f"{part_name}_大小",
                "type": "range",
                "key": f"objects.{part_name}.scale",
                "min": 0.5,
                "max": 2.0,
                "step": 0.1,
                "default": 1.0,
            },
        ])

    return {
        "scene_config": scene_config,
        "diy_params": diy_params,
        "model_data": model_data,  # 更新后的模型数据（含材质）
        "execution_log": [{
            "node": "scene",
            "timestamp": datetime.now().isoformat(),
            "objects_count": len(objects),
            "diy_params_count": len(diy_params),
        }],
    }
