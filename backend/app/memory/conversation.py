"""轻量会话记忆：保存对话摘要、模型快照和最近消息。"""

from __future__ import annotations

import json
import threading
from copy import deepcopy
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


class ConversationStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (BACKEND_DIR / "data" / "conversations.json")
        self._lock = threading.RLock()

    def get(self, conversation_id: str) -> dict | None:
        with self._lock:
            return deepcopy(self._read_all().get(conversation_id))

    def save_turn(
        self,
        conversation_id: str,
        user_id: str,
        prompt: str,
        result: dict,
        client_model: dict | None = None,
        selected_object: str | None = None,
    ) -> dict:
        with self._lock:
            data = self._read_all()
            previous = data.get(conversation_id, {})
            messages = previous.get("messages", [])[-10:]
            messages.extend([
                {"role": "user", "content": prompt, "at": datetime.now().isoformat()},
                {"role": "assistant", "content": result.get("message", "模型已更新"), "at": datetime.now().isoformat()},
            ])
            snapshot = {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "revision": int(previous.get("revision", 0)) + 1,
                "updated_at": datetime.now().isoformat(),
                "intent": result.get("intent") or previous.get("intent"),
                "model_data": result.get("model_data") or client_model or previous.get("model_data"),
                "selected_object": selected_object,
                "messages": messages[-12:],
            }
            data[conversation_id] = snapshot
            self._write_all(data)
            return deepcopy(snapshot)

    def compact_context(self, conversation: dict | None, client_model: dict | None = None, selected_object: str | None = None) -> dict:
        if not conversation and not client_model:
            return {}
        model = client_model or (conversation or {}).get("model_data")
        objects = (model or {}).get("objects", [])
        return {
            "conversation_id": (conversation or {}).get("conversation_id"),
            "revision": (conversation or {}).get("revision", 0),
            "previous_intent": (conversation or {}).get("intent"),
            "selected_object": selected_object or (conversation or {}).get("selected_object"),
            "current_model": {
                "object_name": (model or {}).get("metadata", {}).get("object_name"),
                "parts": [
                    {key: obj.get(key) for key in ("name", "type", "color", "position", "rotation", "scale", "radius", "width", "height", "depth") if key in obj}
                    for obj in objects[:40]
                ],
            } if model else None,
            "recent_messages": (conversation or {}).get("messages", [])[-6:],
        }

    def _read_all(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_all(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.path)


conversation_store = ConversationStore()
