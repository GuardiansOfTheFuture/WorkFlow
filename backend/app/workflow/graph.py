"""
LangGraph 工作流图定义
定义节点、边、条件分支
"""

from langgraph.graph import StateGraph, START, END

from app.workflow.state import SceneState
from app.agents.intent_parser import parse_intent, plan_model  # 合并版：一次 LLM 调用完成意图+规划
from app.generators.parametric import generate_model
from app.generators.material import apply_material
from app.generators.scene import compose_scene


def build_workflow():
    """
    构建工作流图

    第一期：简单线性流程
    START → 意图解析(含规划) → 模型生成 → 材质设置 → 场景组装 → END

    注意：意图解析和模型规划合并为一次 LLM 调用，减少延迟
    """
    graph = StateGraph(SceneState)

    # 注册节点
    graph.add_node("intent_parser", parse_intent)
    graph.add_node("model_planner", plan_model)  # 跳过（已在 intent_parser 中完成）
    graph.add_node("model_generator", generate_model)
    graph.add_node("material", apply_material)
    graph.add_node("scene", compose_scene)

    # 定义边（线性流程）
    graph.add_edge(START, "intent_parser")
    graph.add_edge("intent_parser", "model_planner")
    graph.add_edge("model_planner", "model_generator")
    graph.add_edge("model_generator", "material")
    graph.add_edge("material", "scene")
    graph.add_edge("scene", END)

    # 编译
    workflow = graph.compile()
    return workflow


# 全局工作流实例
workflow = build_workflow()
