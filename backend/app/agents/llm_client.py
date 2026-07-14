"""
LLM 客户端封装
支持 MiMo v2.5 Pro / MiMo v2.5 多模态 / OpenAI
带降级到规则匹配的兜底
"""

import json
import os
import asyncio
from app.config import config


# 尝试导入 OpenAI SDK（兼容 MiMo API）
try:
    from openai import OpenAI, AsyncOpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


# ========== MiMo 模型配置 ==========
MIMO_CONFIG = {
    "mimo_v25_pro": {
        "name": "MiMo v2.5 Pro",
        "base_url": "https://api.xiaomi.com/v1",  # 小米官方 API
        "model": "mimo-v2.5-pro",
        "temperature": 0.1,
        "description": "文本推理，适合意图解析、规划",
    },
    "mimo_v25_multimodal": {
        "name": "MiMo v2.5 多模态",
        "base_url": "https://api.xiaomi.com/v1",
        "model": "mimo-v2.5-multimodal",
        "temperature": 0.1,
        "description": "多模态，支持图片+文本理解",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o",
        "temperature": 0.1,
        "description": "OpenAI GPT-4o",
    },
}


def _get_model_config(model_key: str = None):
    """获取模型配置"""
    if not HAS_OPENAI:
        return None, None, None

    if model_key is None:
        mimo_key = os.getenv("MIMO_API_KEY", "")
        openai_key = os.getenv("OPENAI_API_KEY", "")
        if mimo_key:
            model_key = "mimo_v25_pro"
        elif openai_key:
            model_key = "openai"
        else:
            return None, None, None

    model_config = MIMO_CONFIG.get(model_key)
    if not model_config:
        return None, None, None

    if model_key.startswith("mimo"):
        api_key = os.getenv("MIMO_API_KEY", "")
        base_url = os.getenv("MIMO_BASE_URL", model_config["base_url"])
    else:
        api_key = os.getenv("OPENAI_API_KEY", "")
        base_url = model_config["base_url"]

    if not api_key:
        return None, None, None

    return api_key, base_url, model_config


def get_llm_client(model_key: str = None):
    """获取同步 LLM 客户端（仅用于非 async 场景）"""
    api_key, base_url, model_config = _get_model_config(model_key)
    if not api_key:
        return None, None
    client = OpenAI(api_key=api_key, base_url=base_url)
    return client, model_config


def get_async_llm_client(model_key: str = None):
    """获取异步 LLM 客户端（推荐用于 async 场景）"""
    api_key, base_url, model_config = _get_model_config(model_key)
    if not api_key:
        return None, None
    client = AsyncOpenAI(api_key=api_key, base_url=base_url)
    return client, model_config


async def llm_chat(prompt: str, temperature: float = 0.1, max_tokens: int = 4096,
                   model_key: str = None, system_prompt: str = None) -> str | None:
    """
    异步调用 LLM 对话

    Args:
        prompt: 用户消息
        temperature: 温度
        max_tokens: 最大 token
        model_key: 指定模型（None 则自动选择）
        system_prompt: 系统提示词

    Returns:
        LLM 回复文本，失败返回 None
    """
    client, model_config = get_async_llm_client(model_key)
    if not client:
        return None

    if system_prompt is None:
        system_prompt = "你是一个专业的 3D 内容需求分析和建模专家。请严格返回 JSON 格式。"

    try:
        response = await client.chat.completions.create(
            model=model_config["model"],
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"[LLM Error - {model_config['name']}] {e}")
        return None


async def llm_json(prompt: str, temperature: float = 0.1, model_key: str = None) -> dict | None:
    """
    异步调用 LLM 并解析 JSON 响应

    Returns:
        解析后的 dict，失败返回 None
    """
    text = await llm_chat(prompt, temperature, model_key=model_key)
    if not text:
        return None

    try:
        # 提取 JSON（支持 markdown 代码块和裸 JSON）
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        # 尝试找到 JSON 对象
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            text = text[start:end]
        return json.loads(text.strip())
    except json.JSONDecodeError:
        print(f"[LLM JSON Parse Error] {text[:200]}")
        return None


async def llm_multimodal(text_prompt: str, image_url: str = None,
                         temperature: float = 0.1) -> str | None:
    """
    异步调用多模态 LLM（MiMo v2.5 多模态）

    Args:
        text_prompt: 文本提示
        image_url: 图片 URL（可选）

    Returns:
        LLM 回复文本
    """
    client, model_config = get_async_llm_client("mimo_v25_multimodal")
    if not client:
        # 降级到文本模型
        return await llm_chat(text_prompt, temperature)

    messages = [
        {"role": "system", "content": "你是一个 3D 内容分析专家，支持图片理解。"},
    ]

    if image_url:
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": text_prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        })
    else:
        messages.append({"role": "user", "content": text_prompt})

    try:
        response = await client.chat.completions.create(
            model=model_config["model"],
            temperature=temperature,
            max_tokens=2000,
            messages=messages,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"[Multimodal LLM Error] {e}")
        return await llm_chat(text_prompt, temperature)


def get_model_info() -> dict:
    """获取当前使用的模型信息"""
    mimo_key = os.getenv("MIMO_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    if mimo_key:
        return {
            "provider": "MiMo",
            "model": "mimo-v2.5-pro",
            "multimodal": "mimo-v2.5-multimodal",
            "status": "configured",
        }
    elif openai_key:
        return {
            "provider": "OpenAI",
            "model": "gpt-4o",
            "status": "configured",
        }
    else:
        return {
            "provider": "rule-based",
            "model": "none",
            "status": "no_api_key",
        }
