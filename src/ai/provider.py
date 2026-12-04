
import logging

import httpx

from src.config import settings

logger = logging.getLogger(__name__)


class OllamaProvider:
    """Manage asynchronous communication with the local Ollama API."""

    def __init__(self) -> None:
        self.model = settings.OLLAMA_MODEL
        self.api_url = settings.OLLAMA_API_URL
        self.timeout = 60.0

    async def generate(
        self,
        system_prompt: str,
        user_query: str,
    ) -> str:
        """Generate an AI response using the configured Ollama model."""

        full_prompt = f"{system_prompt}\n\nUSER: {user_query}"

        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": settings.OLLAMA_TEMPERATURE,
                "num_ctx": 4096,
            },
            "keep_alive": "5m",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_url,
                    json=payload,
                )

                response.raise_for_status()

                data = response.json()

                if not isinstance(data, dict):
                    logger.error("Unexpected Ollama response format.")
                    return "Erro: formato de resposta inválido."

                generated_text = data.get("response")

                if not isinstance(generated_text, str):
                    logger.error("Missing or invalid Ollama response field.")
                    return "Erro: resposta inválida do modelo."

                return generated_text

        except httpx.TimeoutException:
            logger.warning("Ollama request timed out.")
            return "Erro: tempo limite de resposta da IA excedido."

        except httpx.ConnectError:
            logger.error("Could not connect to the Ollama API.")
            return "Erro: não foi possível conectar ao Ollama."

        except httpx.HTTPStatusError as exc:
            logger.error(
                "Ollama returned HTTP status %s.",
                exc.response.status_code,
            )
            return f"Erro Ollama: {exc.response.status_code}"

        except httpx.RequestError:
            logger.exception("Ollama request failed.")
            return "Erro na comunicação com o Ollama."

        except ValueError:
            logger.exception("Invalid JSON received from Ollama.")
            return "Erro: resposta inválida da API."
