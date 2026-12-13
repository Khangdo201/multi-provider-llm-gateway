import os
import time
import asyncio
from typing import AsyncGenerator

import openai
import anthropic
import tiktoken

from dotenv import load_dotenv
from src.schemas import StreamChunk, ChunkTelemetry
from src.pricing import PRICING, calculate_cost

load_dotenv()


class GatewayProviderError(Exception):
    pass


class AuthenticationError(GatewayProviderError):
    pass


class RateLimitExceededError(GatewayProviderError):
    pass


class UnifiedLLMGateway:

    def __init__(self):
        self.openai_client = None
        self.anthropic_client = None

    def _get_client(self, provider):
        variable = (
            "OPENAI_API_KEY"
            if provider == "openai"
            else "ANTHROPIC_API_KEY"
        )

        key = os.getenv(variable, "").strip()

        prefix = (
            "sk-" if provider == "openai" else "sk-ant-"
        )

        if not key.startswith(prefix) or len(key) < 20:
            raise AuthenticationError(
                f"Missing or malformed {variable}"
            )

        if provider == "openai":
            if self.openai_client is None:
                self.openai_client = openai.AsyncOpenAI(
                    api_key=key,
                    timeout=60,
                    max_retries=0,
                )
            return self.openai_client

        if self.anthropic_client is None:
            self.anthropic_client = anthropic.AsyncAnthropic(
                api_key=key,
                timeout=60,
                max_retries=0,
            )

        return self.anthropic_client

    async def close(self):
        if self.openai_client is not None:
            await self.openai_client.close()
            self.openai_client = None

        if self.anthropic_client is not None:
            await self.anthropic_client.close()
            self.anthropic_client = None

    @staticmethod
    def count_tokens(text, model):
        try:
            encoder = tiktoken.encoding_for_model(model)
        except KeyError:
            encoder = tiktoken.get_encoding("cl100k_base")

        return len(encoder.encode(
            text, disallowed_special=()
        ))

    async def stream(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
    ) -> AsyncGenerator[StreamChunk, None]:

        if model not in PRICING:
            raise GatewayProviderError("Unsupported model")

        if not prompt.strip():
            raise GatewayProviderError("Prompt cannot be empty")

        if not 0 <= temperature <= 1:
            raise GatewayProviderError(
                "Temperature must be between 0 and 1"
            )

        provider = (
            "openai" if model.startswith("gpt")
            else "anthropic"
        )

        client = self._get_client(provider)

        prompt_tokens = await asyncio.to_thread(
            self.count_tokens, prompt, model
        )

        completion_tokens = 0
        full_text = ""
        first_token = None
        usage_received = False
        start = time.perf_counter()

        def telemetry(estimated=True):
            now = time.perf_counter()
            latency = now - start

            generation_time = (
                now - first_token if first_token else 0
            )

            return ChunkTelemetry(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                ttft_ms=(
                    (first_token - start) * 1000
                    if first_token else 0
                ),
                latency_seconds=latency,
                tokens_per_second=(
                    completion_tokens / generation_time
                    if generation_time > 0 else 0
                ),
                total_cost_usd=calculate_cost(
                    model,
                    prompt_tokens,
                    completion_tokens,
                ),
                estimated=estimated,
            )

        async def text_chunk(text):
            nonlocal full_text
            nonlocal first_token
            nonlocal completion_tokens

            if first_token is None:
                first_token = time.perf_counter()

            full_text += text

            completion_tokens = await asyncio.to_thread(
                self.count_tokens, full_text, model
            )

            return StreamChunk(
                delta_text=text,
                provider=provider,
                model=model,
                telemetry=telemetry(),
            )

        try:
            if provider == "openai":
                response = await client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=temperature,
                    max_completion_tokens=1024,
                    stream=True,
                    stream_options={"include_usage": True},
                )

                async with response:
                    async for chunk in response:
                        if chunk.choices:
                            text = (
                                chunk.choices[0].delta.content
                                or ""
                            )

                            if text:
                                yield await text_chunk(text)

                        if chunk.usage is not None:
                            prompt_tokens = chunk.usage.prompt_tokens
                            completion_tokens = (
                                chunk.usage.completion_tokens
                            )
                            usage_received = True

            else:
                async with client.messages.stream(
                    model=model,
                    max_tokens=1024,
                    temperature=temperature,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                ) as response:

                    async for event in response:
                        if event.type == "message_start":
                            prompt_tokens = (
                                event.message.usage.input_tokens
                            )

                        elif event.type == "content_block_delta":
                            if event.delta.type == "text_delta":
                                text = event.delta.text

                                if text:
                                    yield await text_chunk(text)

                        elif event.type == "message_delta":
                            completion_tokens = (
                                event.usage.output_tokens
                            )

                    message = await response.get_final_message()

                    prompt_tokens = message.usage.input_tokens
                    completion_tokens = message.usage.output_tokens
                    usage_received = True

        except (
            openai.AuthenticationError,
            anthropic.AuthenticationError,
        ):
            raise AuthenticationError(
                "Provider rejected the API credentials"
            ) from None

        except (
            openai.RateLimitError,
            anthropic.RateLimitError,
        ):
            raise RateLimitExceededError(
                "Provider rate limit or quota exceeded"
            ) from None

        except (
            openai.APIConnectionError,
            anthropic.APIConnectionError,
        ):
            raise GatewayProviderError(
                "Unable to connect to the provider"
            ) from None

        except Exception:
            raise GatewayProviderError(
                "Provider request failed"
            ) from None

        yield StreamChunk(
            provider=provider,
            model=model,
            is_final=True,
            telemetry=telemetry(
                estimated=not usage_received
            ),
        )
