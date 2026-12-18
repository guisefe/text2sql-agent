"""Tests for LLMService without calling the real API."""

import pytest

from app.services.llm_service import LLMService


def _mock(output: str) -> LLMService:
    service = LLMService.__new__(LLMService)

    class FakeChoice:
        message = type("M", (), {"content": output})()

    class FakeResponse:
        choices = [FakeChoice()]

    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    return FakeResponse()

    service._client = FakeClient()
    return service


def test_clean_sql_prefix():
    service = _mock("SQL: SELECT * FROM clientes")
    assert service.generate_sql("query", "prompt") == "SELECT * FROM clientes"


def test_clean_markdown_fence():
    service = _mock("```sql\nSELECT * FROM clientes\n```")
    assert service.generate_sql("query", "prompt") == "SELECT * FROM clientes"


def test_clean_whitespace():
    service = _mock("  SELECT *  FROM  clientes  ")
    assert service.generate_sql("query", "prompt") == "SELECT * FROM clientes"


def test_raises_on_empty():
    service = _mock("")
    with pytest.raises(RuntimeError, match="válido"):
        service.generate_sql("query", "prompt")


def test_cached_sql_has_no_provider_time():
    service = _mock("SELECT nome FROM clientes")
    service.generate_sql("clientes", "prompt")
    assert not service.last_cached
    service.generate_sql("clientes", "prompt")
    assert service.last_cached
    assert service.last_inference_ms == 0
    service.generate_sql("clientes", "fallback")
    assert not service.last_cached
