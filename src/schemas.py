from pydantic import BaseModel


class ChunkTelemetry(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    ttft_ms: float = 0.0
    latency_seconds: float = 0.0
    tokens_per_second: float = 0.0
    total_cost_usd: float = 0.0
    estimated: bool = True


class StreamChunk(BaseModel):
    delta_text: str = ""
    provider: str
    model: str
    is_final: bool = False
    telemetry: ChunkTelemetry | None = None
