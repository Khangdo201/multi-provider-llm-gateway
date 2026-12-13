import pytest
import tiktoken

from src.gateway import UnifiedLLMGateway
from src.schemas import StreamChunk
from src.pricing import calculate_cost


@pytest.mark.parametrize("model", [
    "gpt-4o-mini",
    "claude-haiku-4-5-20251001",
])
@pytest.mark.asyncio
async def test_provider_streaming(model):
    gateway = UnifiedLLMGateway()
    chunks = []

    try:
        async for chunk in gateway.stream(
            "Explain Python in one short sentence.",
            model,
        ):
            chunks.append(chunk)

        assert chunks
        assert all(isinstance(c, StreamChunk) for c in chunks)
        assert all(c.model == model for c in chunks)

        expected_provider = (
            "openai" if model.startswith("gpt")
            else "anthropic"
        )

        assert all(
            c.provider == expected_provider for c in chunks
        )

        text = "".join(c.delta_text for c in chunks)
        assert text.strip()

        final = chunks[-1]
        assert final.is_final
        assert final.telemetry is not None

        telemetry = final.telemetry

        assert telemetry.prompt_tokens > 0
        assert telemetry.completion_tokens > 0
        assert telemetry.ttft_ms > 0
        assert telemetry.tokens_per_second > 0
        assert telemetry.total_cost_usd > 0
        assert telemetry.estimated is False

        assert telemetry.total_tokens == (
            telemetry.prompt_tokens
            + telemetry.completion_tokens
        )

        assert telemetry.total_cost_usd == calculate_cost(
            model,
            telemetry.prompt_tokens,
            telemetry.completion_tokens,
        )

    finally:
        await gateway.close()


def test_token_count_accuracy():
    prompt = "Python supports asynchronous programming."
    model = "gpt-4o-mini"

    encoder = tiktoken.encoding_for_model(model)
    expected = len(encoder.encode(prompt))

    actual = UnifiedLLMGateway.count_tokens(prompt, model)

    assert abs(actual - expected) / expected <= 0.10


def test_pricing():
    assert calculate_cost(
        "gpt-4o-mini", 1000, 500
    ) == pytest.approx(0.000450)


def test_negative_token_counts():
    with pytest.raises(ValueError):
        calculate_cost("gpt-4o-mini", -1, 100)
