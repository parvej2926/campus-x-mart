from unittest.mock import MagicMock

import pytest

from llm_assistant import LLMAssistant


def test_gemini_provider_uses_configured_api_key_and_model(monkeypatch):
    monkeypatch.setattr("llm_assistant.settings.GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr("llm_assistant.settings.GEMINI_MODEL", "gemini-test-model")
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Open the Products page."}]}}]
    }
    post = MagicMock(return_value=response)
    monkeypatch.setattr("llm_assistant.requests.post", post)

    assistant = LLMAssistant(provider="gemini")
    result = assistant.ask("Where can I browse?")

    assert assistant.is_available()
    assert result == {"reply": "Open the Products page.", "model": "gemini-test-model"}
    assert post.call_args.args[0].endswith("/models/gemini-test-model:generateContent")
    assert post.call_args.kwargs["headers"]["x-goog-api-key"] == "test-gemini-key"
    assert post.call_args.kwargs["json"]["contents"] == [{"parts": [{"text": "Where can I browse?"}]}]


def test_gemini_provider_reports_missing_key_instead_of_returning_fallback(monkeypatch):
    monkeypatch.setattr("llm_assistant.settings.GEMINI_API_KEY", None)

    assistant = LLMAssistant(provider="gemini")

    assert not assistant.is_available()
    with pytest.raises(RuntimeError, match="Gemini is not configured"):
        assistant.ask("How do I sell a book?")


def test_gemini_provider_failure_does_not_return_canned_fallback(monkeypatch):
    monkeypatch.setattr("llm_assistant.settings.GEMINI_API_KEY", "test-gemini-key")
    response = MagicMock()
    response.status_code = 429
    post = MagicMock(return_value=response)
    monkeypatch.setattr("llm_assistant.requests.post", post)

    assistant = LLMAssistant(provider="gemini")

    with pytest.raises(RuntimeError, match="Gemini request failed with HTTP 429"):
        assistant.ask("How do I sell a book?")
