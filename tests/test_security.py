import pytest
import openai

from src.gateway import (
    UnifiedLLMGateway,
    AuthenticationError,
    GatewayProviderError,
)


@pytest.mark.parametrize("model,variable", [
    ("gpt-4o-mini", "OPENAI_API_KEY"),
    ("claude-haiku-4-5-20251001", "ANTHROPIC_API_KEY"),
])
@pytest.mark.asyncio
async def test_missing_api_key(monkeypatch, model, variable):
    monkeypatch.delenv(variable, raising=False)
    gateway = UnifiedLLMGateway()

    try:
        with pytest.raises(AuthenticationError):
            async for _ in gateway.stream("Hello", model):
                pass
    finally:
        await gateway.close()


@pytest.mark.parametrize("model,variable", [
    ("gpt-4o-mini", "OPENAI_API_KEY"),
    ("claude-haiku-4-5-20251001", "ANTHROPIC_API_KEY"),
])
@pytest.mark.asyncio
async def test_malformed_api_key(monkeypatch, model, variable):
    monkeypatch.setenv(variable, "invalid-key")
    gateway = UnifiedLLMGateway()

    try:
        with pytest.raises(AuthenticationError):
            async for _ in gateway.stream("Hello", model):
                pass
    finally:
        await gateway.close()


@pytest.mark.asyncio
async def test_secret_redaction(monkeypatch):
    secret = "sk-test-secret-not-a-real-key-123456789"

    monkeypatch.setenv("OPENAI_API_KEY", secret)

    async def fake_create(*args, **kwargs):
        raise RuntimeError(f"Request failed: {secret}")

    gateway = UnifiedLLMGateway()

    try:
        client = gateway._get_client("openai")

        monkeypatch.setattr(
            client.chat.completions,
            "create",
            fake_create,
        )

        with pytest.raises(GatewayProviderError) as error:
            async for _ in gateway.stream(
                "Hello", "gpt-4o-mini"
            ):
                pass

        assert secret not in str(error.value)
        assert secret not in repr(error.value)

    finally:
        await gateway.close()
