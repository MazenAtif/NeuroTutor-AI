import httpx

from backend.app.core.config import Settings


class LLMService:

    def __init__(self, settings: Settings):

        self.settings = settings
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.LLM_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float | None = None,
        json_mode: bool = False
    ) -> str:

        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "keep_alive": self.settings.OLLAMA_KEEP_ALIVE,
            "options": {
                "temperature": (
                    temperature
                    if temperature is not None
                    else self.settings.TEMPERATURE
                )
            }
        }

        if json_mode:
            payload["format"] = "json"

        try:

            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )

                response.raise_for_status()

                result = response.json()

                return result["response"].strip()

        except httpx.ConnectError as error:

            raise RuntimeError(
                "Cannot connect to Ollama. "
                "Make sure Ollama is running."
            ) from error

        except httpx.TimeoutException as error:

            raise RuntimeError(
                "LLM request timed out."
            ) from error

        except httpx.HTTPStatusError as error:

            raise RuntimeError(
                f"Ollama error: {error.response.text}"
            ) from error

    async def health_check(self) -> bool:

        try:

            async with httpx.AsyncClient(
                timeout=10
            ) as client:

                response = await client.get(
                    f"{self.base_url}/api/tags"
                )

                response.raise_for_status()

                models = response.json().get("models", [])

                return any(
                    model["name"] == self.model
                    for model in models
                )

        except httpx.HTTPError:

            return False