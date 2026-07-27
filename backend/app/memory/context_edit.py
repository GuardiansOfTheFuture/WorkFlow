"""确定性的常用连续编辑操作，不依赖 LLM。"""

from copy import deepcopy


def apply_contextual_edit(prompt: str, model: dict | None, selected_object: str | None) -> dict | None:
    if not model or not model.get("objects"):
        return None
    lower = prompt.lower().replace(" ", "")
    edit_markers = ("它", "这个", "刚才", "刚刚", "再", "变", "放大", "缩小", "加大", "降低", "抬高")
    if not any(marker in lower for marker in edit_markers):
        return None
    objects = deepcopy(model["objects"])
    whole_model = any(word in lower for word in ("整体", "全部", "整个", "所有"))
    named_targets = [obj for obj in objects if str(obj.get("name", "")).lower() in lower]
    targets = objects if whole_model else named_targets or [obj for obj in objects if not selected_object or obj.get("name") == selected_object]
    if not targets:
        targets = objects
    changed = False
    for word, color in {"红": "#FF3B4F", "蓝": "#348CFF", "绿": "#36D399", "黄": "#FFC857", "黑": "#1A1F2B", "白": "#F4F7FB"}.items():
        if f"{word}色" in lower or f"变{word}" in lower:
            for obj in targets:
                obj["color"] = color
            changed = True
            break
    factor = 1.2 if any(word in lower for word in ("放大", "加大", "大一点", "大些")) else 0.8 if any(word in lower for word in ("缩小", "小一点", "小些")) else None
    if factor:
        for obj in targets:
            obj["scale"] = [round(float(value) * factor, 3) for value in obj.get("scale", [1, 1, 1])]
        changed = True
    delta = -0.15 if any(word in lower for word in ("降低", "低一点", "往下")) else 0.15 if any(word in lower for word in ("抬高", "高一点", "往上")) else 0
    if delta:
        for obj in targets:
            position = list(obj.get("position", [0, 0, 0])); position[1] = round(position[1] + delta, 3); obj["position"] = position
        changed = True
    return {"type": "scene", "objects": objects, "metadata": model.get("metadata", {})} if changed else None
