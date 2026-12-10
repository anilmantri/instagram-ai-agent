import json

import pytest

from app import config, llm


class FakeResp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status, payload or {}, text

    def json(self):
        return self._payload


def gemini_payload(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


@pytest.fixture(autouse=True)
def _cfg(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "gkey")
    monkeypatch.setattr(config, "GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


def test_provider_resolution(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    assert llm.resolve_provider() == "gemini"
    assert llm.resolve_provider("anthropic") == "anthropic"
    assert llm.describe() == "gemini:gemini-test"
    with pytest.raises(ValueError):
        llm.resolve_provider("openai")


def test_gemini_request_and_fenced_json(monkeypatch):
    seen = {}

    def fake_post(url, headers, json, timeout):
        seen.update(url=url, headers=headers, body=json)
        return FakeResp(200, gemini_payload('```json\n{"ok": 1}\n```'))

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.generate_json("sys", "usr", provider="gemini") == {"ok": 1}
    assert "gemini-test:generateContent" in seen["url"]
    assert seen["headers"]["x-goog-api-key"] == "gkey"
    assert "gkey" not in seen["url"]                      # key travels in a header, not the URL
    assert seen["body"]["systemInstruction"]["parts"][0]["text"] == "sys"
    assert seen["body"]["generationConfig"]["maxOutputTokens"] >= 8192


def test_gemini_retries_on_429_then_succeeds(monkeypatch):
    calls = iter([FakeResp(429, text="slow down"), FakeResp(200, gemini_payload('{"a": 2}'))])
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: next(calls))
    assert llm.generate_json("s", "u", provider="gemini") == {"a": 2}


def test_gemini_error_message_has_hint(monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: FakeResp(429, text="quota"))
    with pytest.raises(RuntimeError, match="free-tier rate limit"):
        llm.generate_json("s", "u", provider="gemini")


def test_gemini_requires_key(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm.generate_json("s", "u", provider="gemini")


def test_default_provider_is_anthropic_and_needs_key(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "anthropic")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        llm.generate_json("s", "u")


def test_full_pipeline_with_gemini_mock(monkeypatch, tmp_path):
    from app.main import run_pipeline
    from app.sample import SAMPLE_POST

    monkeypatch.setattr(config, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(llm.httpx, "post",
                        lambda *a, **k: FakeResp(200, gemini_payload(json.dumps(SAMPLE_POST))))
    res = run_pipeline(topic="Circuit breaker", telegram=False, provider="gemini")
    assert res["slides"] == 6 and res["generated_with"] == "gemini:gemini-test"
    assert "Generated with: gemini:gemini-test" in (tmp_path / next(tmp_path.iterdir()).name / "caption.txt").read_text()
