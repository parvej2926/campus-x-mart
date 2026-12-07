from unittest.mock import MagicMock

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


def test_gemini_provider_uses_rule_fallback_when_key_is_missing(monkeypatch):
    monkeypatch.setattr("llm_assistant.settings.GEMINI_API_KEY", None)

    assistant = LLMAssistant(provider="gemini")

    assert not assistant.is_available()
    assert assistant.ask("How do I sell a book?")["model"] == "rule-based-fallback"
