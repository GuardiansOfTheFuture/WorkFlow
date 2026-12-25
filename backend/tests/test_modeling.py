import asyncio

from app.agents.intent_parser import _rule_based_parse, _validate_type
from app.generators.parametric import (
    _assess_model_quality,
    _structured_template_objects,
    _validate_planned_objects,
    generate_model,
)
from app.memory.context_edit import apply_contextual_edit


def test_specialized_categories_are_preserved():
    assert _validate_type("vehicle") == "vehicle"
    assert _validate_type("building") == "building"
    assert _rule_based_parse("生成一辆红色跑车")["type"] == "vehicle"
    assert _rule_based_parse("设计一座未来城堡")["type"] == "building"
    assert _rule_based_parse("三层生日蛋糕")["type"] == "food"


def test_llm_geometry_is_sanitized():
    result = _validate_planned_objects([
        {"name": "车 身", "type": "box", "position": [0, 0.4, 0], "width": 100, "color": "#3366CC"},
        {"name": "wheel", "type": "cylinder", "position": [1, 0.2, 0], "radius": 0.2, "rotation": [1.57, 0, 0]},
        {"name": "bad", "type": "script", "position": [0, 0, 0]},
    ])
    assert len(result) == 2
    # "车 身" 的三个字符（含空格）逐个替换为下划线
    assert result[0]["name"] == "___"
    assert result[0]["width"] == 5
    assert result[1]["rotation"] == [1.57, 0.0, 0.0]


def test_vehicle_template_has_four_distinct_wheels():
    objects = _structured_template_objects("vehicle", "#FF0000")
    wheels = [obj for obj in objects if obj["name"].startswith("wheel")]
    assert len(wheels) == 4
    assert len({tuple(wheel["position"]) for wheel in wheels}) == 4


def test_generator_prefers_geometry_spec():
    state = {
        "intent": {"type": "object"},
        "model_plan": {
            "objects": [
                {"name": "base", "type": "box", "position": [0, 0.2, 0], "width": 1, "height": 0.4, "depth": 1},
                {"name": "top", "type": "sphere", "position": [0, 0.8, 0], "radius": 0.3},
            ]
        },
    }
    result = asyncio.run(generate_model(state))
    assert [obj["name"] for obj in result["model_data"]["objects"]] == ["base", "top"]
    assert result["execution_log"][0]["source"] == "llm_geometry_spec"


def test_quality_gate_detects_collapsed_model():
    quality = _assess_model_quality([
        {"name": "a", "type": "sphere", "position": [0, 0, 0]},
        {"name": "b", "type": "sphere", "position": [0, 0, 0]},
    ], "character")
    assert quality["status"] == "warning"
    assert quality["score"] < 7


def test_context_edit_targets_selected_object():
    model = {"objects": [
        {"name": "body", "type": "box", "position": [0, 1, 0], "color": "#111111"},
        {"name": "wheel", "type": "cylinder", "position": [0, 0.2, 0], "color": "#222222"},
    ], "metadata": {"object_name": "car"}}
    edited = apply_contextual_edit("把它变红再大一点", model, "body")
    assert edited["objects"][0]["color"] == "#FF3B4F"
    assert edited["objects"][0]["scale"] == [1.2, 1.2, 1.2]
    assert edited["objects"][1]["color"] == "#222222"
