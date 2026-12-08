import json

import httpx
import pytest

from src.ai.provider import OllamaProvider
from src.config import settings


@pytest.fixture
def provider():
    """Provide an Ollama provider with predictable configuration."""

    instance = OllamaProvider()
    instance.model = "test-model"
    instance.api_url = "http://localhost:11434/api/generate"

    return instance


@pytest.fixture
def mock_http(monkeypatch):
    """Replace the HTTP transport without making network requests."""

    original_client = httpx.AsyncClient

    def configure(handler):
        transport = httpx.MockTransport(handler)

        def create_client(*args, **kwargs):
            return original_client(
                *args,
                transport=transport,
                **kwargs,
            )

        monkeypatch.setattr(
            "src.ai.provider.httpx.AsyncClient",
            create_client,
        )

    return configure


def test_provider_configuration():
    """Verify the default provider configuration."""

    provider = OllamaProvider()

    assert provider.model == settings.OLLAMA_MODEL
    assert provider.api_url == settings.OLLAMA_API_URL
    assert provider.timeout == 60.0


@pytest.mark.asyncio
async def test_generate_success(provider, mock_http):
    """Return the generated text from a successful response."""

    def handler(request):
        return httpx.Response(
            200,
            json={"response": "Hello from Ollama!"},
        )

    mock_http(handler)

    result = await provider.generate(
        "You are a financial assistant.",
        "What is my balance?",
    )

    assert result == "Hello from Ollama!"


@pytest.mark.asyncio
async def test_request_payload(provider, mock_http):
    """Verify the HTTP method, endpoint and complete request payload."""

    requests_received = []

    def handler(request):
        requests_received.append(request)

        return httpx.Response(
            200,
            json={"response": "Success"},
        )

    mock_http(handler)

    await provider.generate(
        "System instructions",
        "User question",
    )

    assert len(requests_received) == 1

    request = requests_received[0]
    payload = json.loads(request.content)

    assert request.method == "POST"
    assert str(request.url) == provider.api_url

    assert payload == {
        "model": "test-model",
        "prompt": "System instructions\n\nUSER: User question",
        "stream": False,
        "options": {
            "temperature": settings.OLLAMA_TEMPERATURE,
            "num_ctx": 4096,
        },
        "keep_alive": "5m",
    }


@pytest.mark.asyncio
async def test_request_timeout(provider, mock_http):
    """Handle a timeout from the Ollama API."""

    def handler(request):
        raise httpx.ReadTimeout(
            "Simulated timeout",
            request=request,
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == ("Erro: tempo limite de resposta da IA excedido.")


@pytest.mark.asyncio
async def test_connection_error(provider, mock_http):
    """Handle an unavailable Ollama server."""

    def handler(request):
        raise httpx.ConnectError(
            "Simulated connection failure",
            request=request,
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == ("Erro: não foi possível conectar ao Ollama.")


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [400, 404, 429, 500, 503])
async def test_http_status_error(
    provider,
    mock_http,
    status_code,
):
    """Handle unsuccessful HTTP status codes."""

    def handler(request):
        return httpx.Response(
            status_code,
            json={"error": "Simulated HTTP error"},
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == f"Erro Ollama: {status_code}"


@pytest.mark.asyncio
async def test_invalid_json(provider, mock_http):
    """Handle a response containing malformed JSON."""

    def handler(request):
        return httpx.Response(
            200,
            content=b"invalid json",
            headers={
                "Content-Type": "application/json",
            },
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == "Erro: resposta inválida da API."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response_data",
    [
        [],
        ["unexpected"],
        "unexpected string",
        123,
        None,
    ],
)
async def test_invalid_response_format(
    provider,
    mock_http,
    response_data,
):
    """Reject JSON responses that are not dictionaries."""

    def handler(request):
        return httpx.Response(
            200,
            content=json.dumps(response_data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == "Erro: formato de resposta inválido."


@pytest.mark.asyncio
async def test_missing_response_field(provider, mock_http):
    """Reject a JSON object without the response field."""

    def handler(request):
        return httpx.Response(
            200,
            json={"model": "test-model"},
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == "Erro: resposta inválida do modelo."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response_value",
    [
        None,
        123,
        True,
        [],
        {},
    ],
)
async def test_invalid_response_field_type(
    provider,
    mock_http,
    response_value,
):
    """Reject response fields that are not strings."""

    def handler(request):
        return httpx.Response(
            200,
            json={"response": response_value},
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == "Erro: resposta inválida do modelo."


@pytest.mark.asyncio
async def test_generic_request_error(provider, mock_http):
    """Handle other HTTP transport failures."""

    def handler(request):
        raise httpx.ReadError(
            "Simulated transport failure",
            request=request,
        )

    mock_http(handler)

    result = await provider.generate("System", "Question")

    assert result == "Erro na comunicação com o Ollama."
