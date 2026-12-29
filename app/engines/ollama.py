import httpx
from app.core.config import settings


class OllamaEngine:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")

    async def health(self):
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            return response.json()

    async def models(self):
        data = await self.health()
        return data.get("models", [])

    async def chat(self, model, messages, think=False, options=None):
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": True,
                    "think": think,
                    "options": options or {}
                }
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        yield line


ollama = OllamaEngine()
