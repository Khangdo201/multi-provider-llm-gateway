import os
import time
from typing import AsyncGenerator

from dotenv import load_dotenv
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

from src.schemas import StreamChunk, ChunkTelemetry
from src.pricing import calculate_cost

load_dotenv()


class UnifiedLLMGateway:

    async def stream(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
    ) -> AsyncGenerator[StreamChunk, None]:

        start = time.perf_counter()
        first_token = None
        prompt_tokens = 0
        completion_tokens = 0

        if model.startswith("gpt"):
            provider = "openai"

            client = AsyncOpenAI(
                api_key=os.getenv("OPENAI_API_KEY")
            )

            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                stream=True,
                stream_options={"include_usage": True},
            )

            async for chunk in response:
                if chunk.usage:
                    prompt_tokens = chunk.usage.prompt_tokens
                    completion_tokens = chunk.usage.completion_tokens

                if not chunk.choices:
                    continue

                text = chunk.choices[0].delta.content or ""

                if text:
                    if first_token is None:
                        first_token = time.perf_counter()

                    yield StreamChunk(
                        delta_text=text,
                        provider=provider,
                        model=model,
                    )

        else:
            provider = "anthropic"

            client = AsyncAnthropic(
                api_key=os.getenv("ANTHROPIC_API_KEY")
            )

            async with client.messages.stream(
                model=model,
                max_tokens=1024,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ],
            ) as response:

                async for text in response.text_stream:
                    if first_token is None:
                        first_token = time.perf_counter()

                    yield StreamChunk(
                        delta_text=text,
                        provider=provider,
                        model=model,
                    )

                message = await response.get_final_message()

                prompt_tokens = message.usage.input_tokens
                completion_tokens = message.usage.output_tokens

        latency = time.perf_counter() - start

        telemetry = ChunkTelemetry(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            ttft_ms=(first_token - start) * 1000
                if first_token else 0,
            latency_seconds=latency,
            tokens_per_second=completion_tokens / latency
                if latency > 0 else 0,
            total_cost_usd=calculate_cost(
                model,
                prompt_tokens,
                completion_tokens,
            ),
        )

        yield StreamChunk(
            provider=provider,
            model=model,
            is_final=True,
            telemetry=telemetry,
        )
