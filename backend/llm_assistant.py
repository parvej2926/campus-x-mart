import requests

from settings import settings


class LLMAssistant:
    def __init__(self, api_key: str = None, model: str = None, provider: str = None, base_url: str = None):
        self.provider = provider or settings.LLM_PROVIDER
        configured_key = settings.GEMINI_API_KEY if self.provider == "gemini" else settings.OPENAI_API_KEY
        self.api_key = api_key if api_key is not None else configured_key
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        default_models = {
            "openai": "gpt-4o-mini",
            "gemini": settings.GEMINI_MODEL,
            "ollama": settings.OLLAMA_MODEL,
        }
        self.model = model or default_models.get(self.provider, settings.OLLAMA_MODEL)

    def is_available(self):
        return bool(self.api_key) if self.provider in {"openai", "gemini"} else True

    def ask(self, prompt: str):
        return self._ask_provider(prompt)

    def _ask_provider(self, prompt: str):
        if self.provider == "openai" and not self.api_key:
            raise RuntimeError("OpenAI is not configured.")
        if self.provider == "gemini" and not self.api_key:
            raise RuntimeError("Gemini is not configured.")

        if self.provider == "ollama":
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
                timeout=(3, 120),
            )
            if response.status_code >= 400:
                raise RuntimeError(f"Ollama request failed with HTTP {response.status_code}.")
            payload = response.json()
            reply = payload.get("message", {}).get("content")
            if not reply:
                raise RuntimeError("Ollama returned an empty response.")
            return {"reply": reply, "model": self.model}

        if self.provider == "gemini":
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                headers={
                    "x-goog-api-key": self.api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.7},
                },
                timeout=(3, 60),
            )
            if response.status_code >= 400:
                raise RuntimeError(f"Gemini request failed with HTTP {response.status_code}.")
            payload = response.json()
            candidates = payload.get("candidates")
            if not isinstance(candidates, list) or not candidates:
                raise RuntimeError("Gemini returned an empty response.")
            content = candidates[0].get("content")
            if not isinstance(content, dict):
                raise RuntimeError("Gemini returned an empty response.")
            parts = content.get("parts")
            if not isinstance(parts, list):
                raise RuntimeError("Gemini returned an empty response.")
            reply = "\n".join(
                part["text"]
                for part in parts
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            )
            if not reply:
                raise RuntimeError("Gemini returned an empty response.")
            return {"reply": reply, "model": self.model}

        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
            },
            timeout=20,
        )

        if response.status_code >= 400:
            raise RuntimeError(f"LLM request failed with HTTP {response.status_code}.")

        payload = response.json()
        reply = payload["choices"][0]["message"]["content"]
        return {"reply": reply, "model": self.model}