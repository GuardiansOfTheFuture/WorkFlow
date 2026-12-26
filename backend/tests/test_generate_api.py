"""生成接口业务链路测试：入参校验与异常人话报错，不跑真实工作流。"""

import asyncio

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import app.api.generate as generate_api
from app.api.generate import GenerateRequest, generate_3d_model


def test_blank_prompt_is_rejected():
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="   ")


def test_prompt_is_stripped():
    assert GenerateRequest(prompt="  红色跑车  ").prompt == "红色跑车"


def test_conversation_id_rule_matches_query_endpoint():
    with pytest.raises(ValidationError):
        GenerateRequest(prompt="跑车", conversation_id="bad/id!")


def test_workflow_exception_becomes_human_error(monkeypatch):
    async def boom(**kwargs):
        raise RuntimeError("internal secret detail")

    monkeypatch.setattr(generate_api, "execute_workflow", boom)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(generate_3d_model(GenerateRequest(prompt="跑车")))
    assert exc.value.status_code == 500
    assert "internal secret detail" not in exc.value.detail
    assert "稍后重试" in exc.value.detail


def test_failed_result_without_error_field(monkeypatch):
    async def fail(**kwargs):
        return {"success": False}

    monkeypatch.setattr(generate_api, "execute_workflow", fail)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(generate_3d_model(GenerateRequest(prompt="跑车")))
    assert "换个描述" in exc.value.detail


def test_success_with_partial_result_does_not_keyerror(monkeypatch):
    async def ok(**kwargs):
        return {"success": True, "workflow_id": "w1", "conversation_id": "c1"}

    monkeypatch.setattr(generate_api, "execute_workflow", ok)
    resp = asyncio.run(generate_3d_model(GenerateRequest(prompt="跑车")))
    assert resp.success and resp.workflow_id == "w1" and resp.revision == 0
