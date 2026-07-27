"""高保真 3D 资产提供器，支持腾讯混元 HY-3D-Express。"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None


@dataclass
class AssetResult:
    status: str
    provider: str
    asset_url: str | None = None
    job_id: str | None = None
    message: str = ""


class HighFidelityAssetProvider:
    def __init__(self):
        self.endpoint = os.getenv(
            "HIGH_FIDELITY_3D_ENDPOINT",
            "https://tokenhub.tencentmaas.com/v1/api/3d",
        ).rstrip("/")
        self.api_key = os.getenv("HIGH_FIDELITY_3D_API_KEY", "")
        self.provider = os.getenv("HIGH_FIDELITY_3D_PROVIDER", "tencent-hunyuan3d")
        self.model = os.getenv("HIGH_FIDELITY_3D_MODEL", "hy-3d-3.0")
        self.poll_interval = max(1.0, float(os.getenv("HIGH_FIDELITY_3D_POLL_INTERVAL", "4")))
        self.max_wait = max(10, int(os.getenv("HIGH_FIDELITY_3D_MAX_WAIT", "108")))

    @property
    def configured(self) -> bool:
        return bool(self.endpoint and self.api_key and httpx)

    async def generate(self, prompt: str, quality: str = "studio") -> AssetResult:
        if not self.configured:
            return AssetResult(
                status="unavailable",
                provider=self.provider,
                message="未配置腾讯混元 3D Key，已降级为可编辑草模",
            )
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                submitted = await self._post(client, "submit", {
                    "model": self.model,
                    "prompt": prompt,
                    "face_count": 30000,  # 面数适中，生成更快
                    "enable_pbr": True,   # 开启 PBR 材质
                }, headers)
                job_id = _find_value(submitted, ("id", "task_id", "taskId", "job_id", "jobId"))
                direct_url = _find_asset_url(submitted)
                if direct_url:
                    return AssetResult("completed", self.provider, direct_url, str(job_id or ""), "高保真模型生成完成")
                if not job_id:
                    return AssetResult("failed", self.provider, message="混元 3D 提交成功，但响应中没有任务 ID")

                elapsed = 0.0
                while elapsed < self.max_wait:
                    await asyncio.sleep(self.poll_interval)
                    elapsed += self.poll_interval
                    queried = await self._post(client, "query", {
                        "model": self.model,
                        "id": str(job_id),
                    }, headers)
                    asset_url = _find_asset_url(queried)
                    status = str(_find_value(queried, ("status", "state", "task_status", "taskStatus")) or "processing").lower()
                    if asset_url:
                        return AssetResult("completed", self.provider, asset_url, str(job_id), "高保真模型生成完成")
                    if status in {"failed", "error", "cancelled", "canceled", "3", "-1"}:
                        message = _find_value(queried, ("message", "msg", "error", "error_message"))
                        return AssetResult("failed", self.provider, job_id=str(job_id), message=f"混元 3D 任务失败：{message or status}")

                return AssetResult(
                    "processing", self.provider, job_id=str(job_id),
                    message="混元 3D 仍在生成，本次请求已超出同步等待时间",
                )
        except Exception as exc:
            return AssetResult("failed", self.provider, message=f"混元 3D 请求失败：{type(exc).__name__}")

    async def _post(self, client, path: str, payload: dict, headers: dict) -> dict:
        response = await client.post(f"{self.endpoint}/{path}", json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("invalid response")
        return data


def _find_value(data, keys: tuple[str, ...]):
    """兼容 data/result 等包裹层，并避免绑定未经确认的单一返回结构。"""
    if isinstance(data, dict):
        for key in keys:
            if data.get(key) not in (None, ""):
                return data[key]
        for value in data.values():
            found = _find_value(value, keys)
            if found not in (None, ""):
                return found
    elif isinstance(data, list):
        for value in data:
            found = _find_value(value, keys)
            if found not in (None, ""):
                return found
    return None


def _find_asset_url(data) -> str | None:
    """查找 3D 模型资产 URL，兼容 OpenAI 兼容接口的 data 数组格式。"""
    # 优先处理 OpenAI 兼容接口的 data 数组：取 type=glb 或 type=obj
    if isinstance(data, dict):
        data_arr = data.get("data")
        if isinstance(data_arr, list):
            # 优先 GLB，其次 OBJ
            for fmt in ("glb", "gltf", "obj", "fbx", "stl"):
                for entry in data_arr:
                    if isinstance(entry, dict) and entry.get("type") == fmt and isinstance(entry.get("url"), str):
                        return entry["url"]
    # 兼容旧格式：顶层字段查找
    value = _find_value(data, ("asset_url", "model_url", "modelUrl", "glb_url", "glbUrl"))
    if isinstance(value, str) and value.startswith(("https://", "http://")) and _looks_like_glb(value):
        return value
    # 回退：递归搜所有字符串，用 .glb/.gltf 后缀或 format=glb 识别
    for value in _collect_strings(data):
        if value.startswith(("https://", "http://")) and _looks_like_glb(value):
            return value
    return None


def _looks_like_glb(url: str) -> bool:
    clean = url.lower().split("?", 1)[0]
    return clean.endswith((".glb", ".gltf")) or "format=glb" in url.lower()


def _collect_strings(data):
    if isinstance(data, str):
        yield data
    elif isinstance(data, dict):
        for value in data.values():
            yield from _collect_strings(value)
    elif isinstance(data, list):
        for value in data:
            yield from _collect_strings(value)


high_fidelity_provider = HighFidelityAssetProvider()
