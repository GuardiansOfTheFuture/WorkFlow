"""
参数化 3D 模型生成器 v3
支持多种高级几何体：旋转体、挤出体、自定义网格
"""

from datetime import datetime
import re
from app.generators.asset_provider import high_fidelity_provider


# ========== 几何体类型 ==========

"""
支持的几何体类型：
- sphere: 球体
- capsule: 胶囊体（圆柱+半球）
- cylinder: 圆柱
- box: 盒子
- torus: 圆环
- lathe: 旋转体（通过轮廓线旋转生成，更光滑）
- extrude: 挤出体（通过2D形状挤出）
- ellipsoid: 椭球体（非均匀缩放的球）
"""

# ========== 部件定义 v3 ==========

PART_DEFS = {
    # === 头部（椭球，更像真实头部）===
    "head": {
        "shape": "ellipsoid",
        "radius": 0.28,
        "scale": [1, 1.05, 0.95],  # 稍微拉高，前后压扁
        "connect": {"bottom": [0, -0.29, 0]},
    },

    # === 身体（旋转体，光滑的铃铛形）===
    "body": {
        "shape": "lathe",
        # 轮廓线：从底部到顶部的半径变化
        "profile": [
            [0.00, -0.40],  # 底部收窄
            [0.20, -0.35],
            [0.32, -0.20],
            [0.38, 0.00],   # 最宽处
            [0.35, 0.15],
            [0.28, 0.30],
            [0.15, 0.38],   # 顶部收窄
            [0.00, 0.40],
        ],
        "segments": 32,
        "connect": {
            "top": [0, 0.40, 0],
            "left": [-0.38, 0.00, 0],
            "right": [0.38, 0.00, 0],
            "bottom_left": [-0.12, -0.40, 0],
            "bottom_right": [0.12, -0.40, 0],
            "front": [0, 0.05, 0.38],
            "back": [0, 0.05, -0.38],
        },
    },

    # === 肚子（椭球，白色区域）===
    "belly": {
        "shape": "ellipsoid",
        "radius": 0.22,
        "scale": [1, 0.85, 0.5],
        "connect": {"back": [0, 0, -0.11]},
    },

    # === 四臂（胶囊体）===
    "left_arm": {
        "shape": "capsule",
        "radius": 0.055,
        "height": 0.28,
        "connect": {"top": [0, 0.14, 0], "bottom": [0, -0.14, 0]},
    },
    "right_arm": {
        "shape": "capsule",
        "radius": 0.055,
        "height": 0.28,
        "connect": {"top": [0, 0.14, 0], "bottom": [0, -0.14, 0]},
    },

    # === 腿（胶囊体，稍粗）===
    "left_leg": {
        "shape": "capsule",
        "radius": 0.065,
        "height": 0.22,
        "connect": {"top": [0, 0.11, 0], "bottom": [0, -0.11, 0]},
    },
    "right_leg": {
        "shape": "capsule",
        "radius": 0.065,
        "height": 0.22,
        "connect": {"top": [0, 0.11, 0], "bottom": [0, -0.11, 0]},
    },

    # === 脚（扁平椭球）===
    "left_foot": {
        "shape": "ellipsoid",
        "radius": 0.09,
        "scale": [1, 0.4, 1.3],  # 扁平，前后拉长
        "connect": {"top": [0, 0.04, 0]},
    },
    "right_foot": {
        "shape": "ellipsoid",
        "radius": 0.09,
        "scale": [1, 0.4, 1.3],
        "connect": {"top": [0, 0.04, 0]},
    },

    # === 眼睛（白色椭球 + 黑色瞳孔）===
    "left_eye": {
        "shape": "ellipsoid",
        "radius": 0.075,
        "scale": [1, 1.1, 0.5],
        "connect": {"back": [0, 0, -0.04]},
    },
    "right_eye": {
        "shape": "ellipsoid",
        "radius": 0.075,
        "scale": [1, 1.1, 0.5],
        "connect": {"back": [0, 0, -0.04]},
    },
    "left_pupil": {
        "shape": "ellipsoid",
        "radius": 0.035,
        "scale": [1, 1, 0.5],
        "connect": {"back": [0, 0, -0.02]},
    },
    "right_pupil": {
        "shape": "ellipsoid",
        "radius": 0.035,
        "scale": [1, 1, 0.5],
        "connect": {"back": [0, 0, -0.02]},
    },

    # === 鼻子（红色小球）===
    "nose": {
        "shape": "sphere",
        "radius": 0.045,
        "connect": {"back": [0, 0, -0.045]},
    },

    # === 嘴巴（挤出弧线）===
    "mouth": {
        "shape": "torus",
        "radius": 0.12,
        "tube": 0.008,
        "connect": {"back": [0, 0, -0.12]},
    },

    # === 铃铛（球 + 扁环）===
    "bell": {
        "shape": "ellipsoid",
        "radius": 0.075,
        "scale": [1, 0.9, 1],
        "connect": {"top": [0, 0.07, 0]},
    },
    "bell_ring": {
        "shape": "torus",
        "radius": 0.08,
        "tube": 0.012,
        "connect": {"top": [0, 0.01, 0]},
    },

    # === 项圈（环形）===
    "collar": {
        "shape": "torus",
        "radius": 0.22,
        "tube": 0.025,
        "connect": {"bottom": [0, -0.025, 0]},
    },

    # === 口袋（扁平椭球）===
    "pocket": {
        "shape": "ellipsoid",
        "radius": 0.15,
        "scale": [1, 0.8, 0.3],
        "connect": {"back": [0, 0, -0.05]},
    },

    # === 胡须（细圆柱）===
    "whisker_left": {
        "shape": "cylinder",
        "radius": 0.006,
        "height": 0.15,
        "connect": {"right": [0.075, 0, 0]},
    },
    "whisker_right": {
        "shape": "cylinder",
        "radius": 0.006,
        "height": 0.15,
        "connect": {"left": [-0.075, 0, 0]},
    },

    # === 帽子（旋转体）===
    "hat": {
        "shape": "lathe",
        "profile": [
            [0.00, 0.00],
            [0.22, 0.00],
            [0.25, 0.02],
            [0.25, 0.08],
            [0.22, 0.10],
            [0.00, 0.10],
        ],
        "segments": 24,
        "connect": {"bottom": [0, 0, 0]},
    },

    # === 翅膀（挤出体，有弧度）===
    "left_wing": {
        "shape": "lathe",
        "profile": [
            [0.00, -0.15],
            [0.08, -0.12],
            [0.12, -0.05],
            [0.10, 0.05],
            [0.05, 0.12],
            [0.00, 0.15],
        ],
        "segments": 16,
        "connect": {"right": [0.06, 0, 0]},
    },
    "right_wing": {
        "shape": "lathe",
        "profile": [
            [0.00, -0.15],
            [0.08, -0.12],
            [0.12, -0.05],
            [0.10, 0.05],
            [0.05, 0.12],
            [0.00, 0.15],
        ],
        "segments": 16,
        "connect": {"left": [-0.06, 0, 0]},
    },

    # === 尾巴（小球）===
    "tail": {
        "shape": "sphere",
        "radius": 0.055,
        "connect": {"front": [0, 0, 0.055]},
    },

    # === 眼镜（双环）===
    "glasses": {
        "shape": "torus",
        "radius": 0.09,
        "tube": 0.012,
        "connect": {"back": [0, 0, -0.09]},
    },

    # === 场景 ===
    "ground": {
        "shape": "box",
        "width": 4.0, "height": 0.03, "depth": 4.0,
        "connect": {},
    },
    "base": {
        "shape": "box",
        "width": 1.5, "height": 0.03, "depth": 1.5,
        "connect": {},
    },

    # === 通用 ===
    "main_body": {
        "shape": "ellipsoid",
        "radius": 0.5,
        "scale": [1, 1, 1],
        "connect": {},
    },
}

# ========== 默认颜色 ==========
DEFAULT_COLORS = {
    "head": "#0097E6", "body": "#0097E6", "belly": "#FFFFFF",
    "left_arm": "#0097E6", "right_arm": "#0097E6",
    "left_leg": "#0097E6", "right_leg": "#0097E6",
    "left_foot": "#FFFFFF", "right_foot": "#FFFFFF",
    "left_eye": "#FFFFFF", "right_eye": "#FFFFFF",
    "left_pupil": "#1A1A2E", "right_pupil": "#1A1A2E",
    "nose": "#FF0000", "mouth": "#E63946",
    "bell": "#FFD700", "bell_ring": "#B8860B",
    "collar": "#FF0000", "pocket": "#FFFFFF",
    "whisker_left": "#333333", "whisker_right": "#333333",
    "hat": "#FF4081", "tail": "#FF0000",
    "left_wing": "#FFFFFF", "right_wing": "#FFFFFF",
    "glasses": "#333333",
    "ground": "#8BC34A", "base": "#EEEEEE",
    "main_body": "#FF6B6B",
    # 车辆
    "chassis": "#1A1A2E", "hood": "#FF0000", "trunk": "#FF0000",
    "cabin": "#0066CC", "wheel": "#1A1A2E", "headlight": "#FFD600",
    "taillight": "#FF0000", "spoiler": "#1A1A2E", "bumper": "#9E9E9E",
    # 建筑
    "foundation": "#9E9E9E", "wall": "#FFFFFF", "roof": "#8B4513",
    "door": "#8B4513", "window_box": "#0066CC", "tower": "#9E9E9E",
    "pillar": "#FFFFFF", "fence_post": "#8B4513",
    # 食物
    "cake_layer": "#FFF9C4", "frosting": "#FFFFFF", "candle": "#FF4081",
    "cherry_top": "#FF0000", "icing_drip": "#FFFFFF",
    # 自然
    "mountain_body": "#9E9E9E", "crater": "#FF0000", "lava_flow": "#FF6B00",
    "tree_trunk": "#8B4513", "tree_canopy": "#00E676", "rock": "#757575",
    "cloud_puff": "#FFFFFF", "water_surface": "#0066CC",
    # 太阳系
    "planet": "#0066CC", "orbit_ring": "#9E9E9E", "star_small": "#FFD600",
    "sun_body": "#FFD600",
}

# 不应被主色覆盖
PRESERVE_COLOR = {
    "left_eye", "right_eye", "left_pupil", "right_pupil",
    "ground", "base", "glasses", "whisker_left", "whisker_right",
    "belly", "pocket", "collar", "bell_ring",
}

# 强调色部件
ACCENT_PARTS = {"nose", "bell", "tail", "hat", "mouth"}

# ========== 拼装规则（按类别分组）==========

# 通用部件定义（车辆/建筑/食物/场景等）
EXTRA_PART_DEFS = {
    # === 车辆部件 ===
    "chassis": {"shape": "box", "width": 0.8, "height": 0.15, "depth": 0.4, "connect": {"top": [0, 0.075, 0], "bottom": [0, -0.075, 0], "front": [0.4, 0, 0], "back": [-0.4, 0, 0]}},
    "hood": {"shape": "box", "width": 0.3, "height": 0.08, "depth": 0.35, "connect": {"back": [-0.15, 0, 0]}},
    "trunk": {"shape": "box", "width": 0.25, "height": 0.1, "depth": 0.35, "connect": {"front": [0.125, 0, 0]}},
    "cabin": {"shape": "box", "width": 0.4, "height": 0.25, "depth": 0.35, "connect": {"bottom": [0, -0.125, 0]}},
    "wheel": {"shape": "cylinder", "radius": 0.12, "height": 0.06, "connect": {"top": [0, 0.03, 0]}},
    "headlight": {"shape": "sphere", "radius": 0.03, "connect": {"back": [0, 0, -0.03]}},
    "taillight": {"shape": "sphere", "radius": 0.025, "connect": {"front": [0, 0, 0.025]}},
    "spoiler": {"shape": "box", "width": 0.3, "height": 0.08, "depth": 0.04, "connect": {"bottom": [0, -0.04, 0]}},
    "bumper": {"shape": "box", "width": 0.7, "height": 0.06, "depth": 0.08, "connect": {"back": [0, 0, -0.04]}},

    # === 建筑部件 ===
    "foundation": {"shape": "box", "width": 1.0, "height": 0.1, "depth": 0.8, "connect": {"top": [0, 0.05, 0]}},
    "wall": {"shape": "box", "width": 1.0, "height": 0.6, "depth": 0.05, "connect": {"bottom": [0, -0.3, 0], "top": [0, 0.3, 0]}},
    "roof": {"shape": "cone", "radius": 0.65, "height": 0.35, "connect": {"bottom": [0, -0.175, 0]}},
    "door": {"shape": "box", "width": 0.15, "height": 0.3, "depth": 0.06, "connect": {"back": [0, 0, -0.03]}},
    "window_box": {"shape": "box", "width": 0.12, "height": 0.12, "depth": 0.04, "connect": {"back": [0, 0, -0.02]}},
    "tower": {"shape": "cylinder", "radius": 0.12, "height": 0.5, "connect": {"bottom": [0, -0.25, 0]}},
    "pillar": {"shape": "cylinder", "radius": 0.04, "height": 0.5, "connect": {"bottom": [0, -0.25, 0]}},
    "fence_post": {"shape": "cylinder", "radius": 0.02, "height": 0.3, "connect": {"bottom": [0, -0.15, 0]}},

    # === 食物部件 ===
    "cake_layer": {"shape": "cylinder", "radius": 0.3, "height": 0.12, "connect": {"top": [0, 0.06, 0], "bottom": [0, -0.06, 0]}},
    "frosting": {"shape": "cylinder", "radius": 0.32, "height": 0.03, "connect": {"bottom": [0, -0.015, 0]}},
    "candle": {"shape": "cylinder", "radius": 0.01, "height": 0.08, "connect": {"bottom": [0, -0.04, 0]}},
    "cherry_top": {"shape": "sphere", "radius": 0.025, "connect": {"bottom": [0, -0.025, 0]}},
    "icing_drip": {"shape": "ellipsoid", "radius": 0.03, "scale": [1, 1.5, 1], "connect": {"top": [0, 0.045, 0]}},

    # === 自然/场景部件 ===
    "mountain_body": {"shape": "cone", "radius": 1.0, "height": 1.2, "connect": {"top": [0, 0.6, 0]}},
    "crater": {"shape": "torus", "radius": 0.2, "tube": 0.05, "connect": {"bottom": [0, -0.05, 0]}},
    "lava_flow": {"shape": "cylinder", "radius": 0.08, "height": 0.5, "connect": {"top": [0, 0.25, 0]}},
    "tree_trunk": {"shape": "cylinder", "radius": 0.05, "height": 0.4, "connect": {"top": [0, 0.2, 0], "bottom": [0, -0.2, 0]}},
    "tree_canopy": {"shape": "sphere", "radius": 0.2, "connect": {"bottom": [0, -0.2, 0]}},
    "rock": {"shape": "ellipsoid", "radius": 0.15, "scale": [1.2, 0.7, 1], "connect": {}},
    "cloud_puff": {"shape": "ellipsoid", "radius": 0.15, "scale": [1.5, 0.8, 1], "connect": {}},
    "water_surface": {"shape": "box", "width": 2.0, "height": 0.02, "depth": 2.0, "connect": {}},

    # === 太阳系部件 ===
    "planet": {"shape": "sphere", "radius": 0.15, "connect": {}},
    "orbit_ring": {"shape": "torus", "radius": 1.0, "tube": 0.005, "connect": {}},
    "star_small": {"shape": "sphere", "radius": 0.02, "connect": {}},
    "sun_body": {"shape": "sphere", "radius": 0.4, "connect": {}},
}

# 合并到 PART_DEFS
PART_DEFS.update(EXTRA_PART_DEFS)

# 角色拼装规则
CHARACTER_RULES = [
    ("head", "bottom", "body", "top"),
    ("body", "left", "left_arm", "top"),
    ("body", "right", "right_arm", "top"),
    ("body", "bottom_left", "left_leg", "top"),
    ("body", "bottom_right", "right_leg", "top"),
    ("left_leg", "bottom", "left_foot", "top"),
    ("right_leg", "bottom", "right_foot", "top"),
    ("body", "front", "bell", "top"),
    ("body", "front", "belly", "back"),
    ("body", "front", "pocket", "back"),
    ("body", "top", "collar", "bottom"),
    ("bell", "bottom", "bell_ring", "top"),
    ("head", "front", "left_eye", "back"),
    ("head", "front", "right_eye", "back"),
    ("head", "front", "nose", "back"),
    ("head", "front", "mouth", "back"),
    ("left_eye", "front", "left_pupil", "back"),
    ("right_eye", "front", "right_pupil", "back"),
    ("head", "top", "hat", "bottom"),
    ("head", "front", "glasses", "back"),
    ("nose", "left", "whisker_left", "right"),
    ("nose", "right", "whisker_right", "left"),
    ("body", "back", "tail", "front"),
    ("body", "left", "left_wing", "right"),
    ("body", "right", "right_wing", "left"),
]

# 车辆拼装规则
VEHICLE_RULES = [
    ("chassis", "top", "cabin", "bottom"),
    ("chassis", "front", "hood", "back"),
    ("chassis", "back", "trunk", "front"),
    ("chassis", "bottom", "wheel", "top"),  # 4个轮子通过位置区分
    ("hood", "front", "headlight", "back"),
    ("trunk", "back", "taillight", "front"),
    ("chassis", "back", "spoiler", "bottom"),
    ("chassis", "front", "bumper", "back"),
]

# 建筑拼装规则
BUILDING_RULES = [
    ("foundation", "top", "wall", "bottom"),
    ("wall", "top", "roof", "bottom"),
    ("wall", "front", "door", "back"),
    ("wall", "front", "window_box", "back"),
    ("foundation", "top", "pillar", "bottom"),
]

# 食物拼装规则
FOOD_RULES = [
    ("cake_layer", "top", "cake_layer", "bottom"),  # 多层叠加
    ("cake_layer", "top", "frosting", "bottom"),
    ("frosting", "top", "candle", "bottom"),
    ("frosting", "top", "cherry_top", "bottom"),
]

# 场景拼装规则
SCENE_RULES = [
    ("mountain_body", "top", "crater", "bottom"),
    ("mountain_body", "bottom", "lava_flow", "top"),
    ("tree_trunk", "top", "tree_canopy", "bottom"),
]

# 默认规则（兼容未知类型）
DEFAULT_RULES = CHARACTER_RULES

# 规则映射
ASSEMBLY_RULES_MAP = {
    "character": CHARACTER_RULES,
    "vehicle": VEHICLE_RULES,
    "building": BUILDING_RULES,
    "food": FOOD_RULES,
    "scene": SCENE_RULES,
    "object": DEFAULT_RULES,
    "data_viz": DEFAULT_RULES,
}

# 默认使用角色规则
ASSEMBLY_RULES = CHARACTER_RULES


def _resolve_positions(parts_list: list, color_hint: str, color_scheme: dict, obj_type: str = "object") -> list:
    """相对定位拼装引擎，根据物体类型选择拼装规则"""
    if not parts_list:
        return []

    # 根据物体类型选择拼装规则
    rules = ASSEMBLY_RULES_MAP.get(obj_type, DEFAULT_RULES)

    # 确定根部件（不同类型有不同的根部件）
    root_candidates = {
        "character": ["body", "head", "main_body"],
        "vehicle": ["chassis", "body", "main_body"],
        "building": ["foundation", "wall", "main_body"],
        "food": ["cake_layer", "base", "main_body"],
        "scene": ["mountain_body", "ground", "main_body"],
        "object": ["main_body", "body"],
        "data_viz": ["base", "main_body"],
    }

    candidates = root_candidates.get(obj_type, ["main_body", "body"])
    root = parts_list[0]  # 默认第一个
    for c in candidates:
        if c in parts_list:
            root = c
            break

    positions = {}

    # 根部件放在合适高度
    root_def = PART_DEFS.get(root, {})
    if root_def.get("shape") == "lathe":
        # 旋转体：取轮廓线最高点作为半径
        profile = root_def.get("profile", [[0, 0]])
        max_y = max(p[1] for p in profile)
        positions[root] = [0, max_y + 0.05, 0]
    else:
        r = root_def.get("radius", 0.5)
        sy = root_def.get("scale", [1, 1, 1])[1]
        positions[root] = [0, r * sy + 0.05, 0]

    # BFS 拼装
    visited = {root}
    queue = [root]

    while queue:
        current = queue.pop(0)
        current_pos = positions[current]
        current_def = PART_DEFS.get(current, {})
        current_connect = current_def.get("connect", {})

        for rule in rules:
            part_a, slot_a, part_b, slot_b = rule

            if part_a == current and part_b in parts_list and part_b not in visited:
                from_point = current_connect.get(slot_a, [0, 0, 0])
                to_def = PART_DEFS.get(part_b, {})
                to_point = to_def.get("connect", {}).get(slot_b, [0, 0, 0])
                to_pos = [
                    current_pos[0] + from_point[0] - to_point[0],
                    current_pos[1] + from_point[1] - to_point[1],
                    current_pos[2] + from_point[2] - to_point[2],
                ]
                positions[part_b] = to_pos
                visited.add(part_b)
                queue.append(part_b)

            elif part_b == current and part_a in parts_list and part_a not in visited:
                from_point = current_connect.get(slot_b, [0, 0, 0])
                to_def = PART_DEFS.get(part_a, {})
                to_point = to_def.get("connect", {}).get(slot_a, [0, 0, 0])
                to_pos = [
                    current_pos[0] + from_point[0] - to_point[0],
                    current_pos[1] + from_point[1] - to_point[1],
                    current_pos[2] + from_point[2] - to_point[2],
                ]
                positions[part_a] = to_pos
                visited.add(part_a)
                queue.append(part_a)

    # 未连接部件
    for part in parts_list:
        if part not in positions:
            if part in ("ground", "base"):
                positions[part] = [0, -0.015, 0]
            else:
                positions[part] = [0, 0, 0]

    # 构建对象列表
    objects = []
    for part_name in parts_list:
        part_def = PART_DEFS.get(part_name, PART_DEFS["main_body"])
        pos = positions.get(part_name, [0, 0, 0])

        # 颜色
        if part_name in PRESERVE_COLOR:
            color = DEFAULT_COLORS.get(part_name, "#CCCCCC")
        elif part_name in ACCENT_PARTS:
            color = color_scheme.get("强调色") or DEFAULT_COLORS.get(part_name, "#CCCCCC")
        elif color_hint and part_name not in PRESERVE_COLOR:
            color = color_hint
        else:
            color = DEFAULT_COLORS.get(part_name, "#CCCCCC")

        obj = {
            "name": part_name,
            "type": part_def["shape"],
            "color": color,
            "position": [round(p, 3) for p in pos],
        }

        # 形状参数
        if "radius" in part_def:
            obj["radius"] = part_def["radius"]
        if "height" in part_def:
            obj["height"] = part_def["height"]
        if "width" in part_def:
            obj["width"] = part_def["width"]
        if "depth" in part_def:
            obj["depth"] = part_def["depth"]
        if "tube" in part_def:
            obj["tube"] = part_def["tube"]
        if "scale" in part_def:
            obj["scale"] = part_def["scale"]
        if "profile" in part_def:
            obj["profile"] = part_def["profile"]
        if "segments" in part_def:
            obj["segments"] = part_def["segments"]

        objects.append(obj)

    return objects


async def generate_model(state: dict) -> dict:
    """模型生成节点"""
    model_plan = state.get("model_plan", {})
    intent = state.get("intent", {})
    parts = model_plan.get("parts", ["main_body"])
    color_hint = model_plan.get("color_hint")
    color_scheme = model_plan.get("color_scheme", {})
    obj_type = intent.get("type", "object")
    generation_mode = state.get("generation_mode", "draft")

    asset_result = None
    if generation_mode == "studio":
        asset_result = await high_fidelity_provider.generate(state.get("user_input", ""), quality="studio")
        if asset_result.asset_url:
            model_data = {
                "type": "asset",
                "asset": {
                    "url": asset_result.asset_url,
                    "format": "glb",
                    "provider": asset_result.provider,
                    "pbr": True,
                },
                "objects": [],
                "metadata": {
                    "object_name": model_plan.get("object_name", "unknown"),
                    "style": "高保真 PBR",
                    "parts_count": 1,
                    "generation_mode": "studio",
                    "quality": {"score": 8, "status": "asset", "issues": [], "geometry": 8, "realism": 8},
                },
            }
            return {
                "model_data": model_data,
                "execution_log": [{
                    "node": "model_generator", "timestamp": datetime.now().isoformat(),
                    "objects_count": 1, "parts": ["glb_asset"], "source": "high_fidelity_asset", "quality_score": 8,
                }],
            }

    planned_objects = _validate_planned_objects(model_plan.get("objects", []))
    if planned_objects:
        # LLM 已给出明确的几何规格时，保留其构图，而不是再压回固定零件模板。
        objects = planned_objects
        generation_source = "llm_geometry_spec"
    elif obj_type in {"vehicle", "building", "food"}:
        # 没有 LLM 时也生成可辨识的成品，而非将知识库里的未知零件退化为球体。
        objects = _structured_template_objects(obj_type, color_hint or color_scheme.get("主色"))
        generation_source = f"{obj_type}_template"
    else:
        valid_parts = [part for part in parts if part in PART_DEFS]
        objects = _resolve_positions(valid_parts or ["main_body"], color_hint, color_scheme, obj_type)
        generation_source = "part_assembly"

    quality = _assess_model_quality(objects, obj_type, generation_source)
    if asset_result:
        quality["issues"].append(asset_result.message)

    model_data = {
        "type": "scene",
        "objects": objects,
        "metadata": {
            "object_name": model_plan.get("object_name", "unknown"),
            "style": model_plan.get("style", "3D卡通"),
            "parts_count": len(objects),
            "quality": quality,
            "generation_mode": "draft",
            "requested_mode": generation_mode,
            "asset_job": {
                "status": asset_result.status,
                "job_id": asset_result.job_id,
                "provider": asset_result.provider,
                "message": asset_result.message,
            } if asset_result else None,
        },
    }

    return {
        "model_data": model_data,
        "execution_log": [{
            "node": "model_generator",
            "timestamp": datetime.now().isoformat(),
            "objects_count": len(objects),
            "parts": [o["name"] for o in objects],
            "source": generation_source,
            "quality_score": quality["score"],
        }],
    }


def _assess_model_quality(objects: list, obj_type: str, generation_source: str = "part_assembly") -> dict:
    """快速、确定性的完整性检查，为 UI 和后续自动重试提供依据。"""
    issues = []
    if not objects:
        return {"score": 0, "status": "failed", "issues": ["没有生成任何几何对象"]}
    positions = [tuple(obj.get("position", [0, 0, 0])) for obj in objects]
    if len(objects) > 1 and len(set(positions)) == 1:
        issues.append("所有部件位置重叠")
    if any(obj.get("type") not in ALLOWED_SHAPES for obj in objects):
        issues.append("包含不支持的几何类型")
    if obj_type in {"vehicle", "building", "food", "character"} and len(objects) < 3:
        issues.append(f"{obj_type} 模型部件过少")
    geometry_score = max(0, 10 - len(issues) * 3)
    # 基础体拼装只能代表草模完整性，不能被误认为视觉写实质量。
    realism_score = 3 if generation_source.endswith("template") else 4 if generation_source in {"part_assembly", "llm_geometry_spec"} else 2
    if not issues:
        issues.append("当前为参数化草模；缺少精细网格、倒角、UV 与 PBR 纹理")
    return {
        "score": realism_score,
        "geometry": geometry_score,
        "realism": realism_score,
        "status": "draft" if geometry_score >= 7 else "warning",
        "issues": issues,
    }


ALLOWED_SHAPES = {"sphere", "ellipsoid", "capsule", "cylinder", "cone", "box", "torus", "lathe"}
DIMENSION_KEYS = {"radius", "height", "width", "depth", "tube"}
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _validate_planned_objects(raw_objects: list) -> list:
    """将不可信的 LLM 规格收敛为前端可以安全渲染的对象。"""
    if not isinstance(raw_objects, list):
        return []
    objects, names = [], set()
    for index, raw in enumerate(raw_objects[:40]):
        if not isinstance(raw, dict) or raw.get("type") not in ALLOWED_SHAPES:
            continue
        position = raw.get("position")
        if not isinstance(position, list) or len(position) != 3 or not all(isinstance(v, (int, float)) for v in position):
            continue
        name = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw.get("name", f"part_{index}")))[:48] or f"part_{index}"
        if name in names:
            name = f"{name}_{index}"
        names.add(name)
        obj = {
            "name": name,
            "type": raw["type"],
            "position": [round(max(-5, min(5, float(v))), 3) for v in position],
            "color": raw.get("color") if isinstance(raw.get("color"), str) and HEX_COLOR.match(raw["color"]) else "#8AA4C8",
        }
        for key in DIMENSION_KEYS:
            value = raw.get(key)
            if isinstance(value, (int, float)):
                obj[key] = round(max(0.01, min(5, float(value))), 3)
        scale = raw.get("scale")
        if isinstance(scale, list) and len(scale) == 3 and all(isinstance(v, (int, float)) for v in scale):
            obj["scale"] = [round(max(0.05, min(5, float(v))), 3) for v in scale]
        rotation = raw.get("rotation")
        if isinstance(rotation, list) and len(rotation) == 3 and all(isinstance(v, (int, float)) for v in rotation):
            obj["rotation"] = [round(float(v), 3) for v in rotation]
        objects.append(obj)
    return objects if len(objects) >= 2 else []


def _structured_template_objects(obj_type: str, primary_color: str | None) -> list:
    color = primary_color if isinstance(primary_color, str) and HEX_COLOR.match(primary_color) else "#D94B4B"
    templates = {
        "vehicle": [
            ("chassis", "box", [0, 0.35, 0], {"width": 1.9, "height": 0.35, "depth": 0.9}, color),
            ("cabin", "box", [-0.15, 0.72, 0], {"width": 0.95, "height": 0.45, "depth": 0.78}, "#8EC5E8"),
            ("wheel_fl", "cylinder", [0.62, 0.2, 0.52], {"radius": 0.23, "height": 0.16}, "#20242A"),
            ("wheel_fr", "cylinder", [0.62, 0.2, -0.52], {"radius": 0.23, "height": 0.16}, "#20242A"),
            ("wheel_rl", "cylinder", [-0.62, 0.2, 0.52], {"radius": 0.23, "height": 0.16}, "#20242A"),
            ("wheel_rr", "cylinder", [-0.62, 0.2, -0.52], {"radius": 0.23, "height": 0.16}, "#20242A"),
        ],
        "building": [
            ("foundation", "box", [0, 0.1, 0], {"width": 1.8, "height": 0.2, "depth": 1.4}, "#B8B8B8"),
            ("house", "box", [0, 0.75, 0], {"width": 1.55, "height": 1.1, "depth": 1.2}, color),
            ("roof", "cone", [0, 1.48, 0], {"radius": 1.18, "height": 0.65}, "#7B3F2A"),
            ("door", "box", [0, 0.55, 0.63], {"width": 0.3, "height": 0.6, "depth": 0.05}, "#603813"),
        ],
        "food": [
            ("cake_base", "cylinder", [0, 0.2, 0], {"radius": 0.72, "height": 0.4}, color),
            ("cake_top", "cylinder", [0, 0.48, 0], {"radius": 0.62, "height": 0.2}, "#FFF2F7"),
            ("cherry", "sphere", [0, 0.68, 0], {"radius": 0.12}, "#D62828"),
        ],
    }
    result = []
    for name, shape, position, dimensions, obj_color in templates[obj_type]:
        obj = {"name": name, "type": shape, "position": position, "color": obj_color, **dimensions}
        if name.startswith("wheel"):
            obj["rotation"] = [1.571, 0, 0]
        result.append(obj)
    return result
