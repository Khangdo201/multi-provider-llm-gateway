import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
import streamlit as st

from src.gateway import (
    UnifiedLLMGateway,
    GatewayProviderError,
)
from src.pricing import PRICING

st.set_page_config(
    page_title="Multi-Provider LLM Gateway",
    page_icon="AI",
    layout="wide",
)

st.title("Multi-Provider LLM Gateway")
st.caption("Real-Time Streaming and Telemetry Engine")

st.sidebar.header("Model Configuration")

provider = st.sidebar.selectbox(
    "AI Provider",
    ["OpenAI", "Anthropic"],
)

models = [
    model for model in PRICING
    if model.startswith(
        "gpt" if provider == "OpenAI" else "claude"
    )
]

model = st.sidebar.selectbox("Model", models)

temperature = st.sidebar.slider(
    "Temperature",
    min_value=0.0,
    max_value=1.0,
    value=0.7,
    step=0.1,
    disabled=(provider == "Anthropic"),
)

if provider == "Anthropic":
    st.sidebar.caption(
        "Temperature is not supported by the installed Anthropic SDK."
    )

st.sidebar.divider()
st.sidebar.header("Live Telemetry")

ttft_metric = st.sidebar.empty()
speed_metric = st.sidebar.empty()
prompt_metric = st.sidebar.empty()
completion_metric = st.sidebar.empty()
total_metric = st.sidebar.empty()
cost_metric = st.sidebar.empty()
latency_metric = st.sidebar.empty()
usage_status = st.sidebar.empty()

ttft_metric.metric("Time to First Token", "0 ms")
speed_metric.metric("Generation Speed", "0 t/s")
prompt_metric.metric("Prompt Tokens", 0)
completion_metric.metric("Completion Tokens", 0)
total_metric.metric("Total Tokens", 0)
cost_metric.metric("Execution Cost", "$0.000000")
latency_metric.metric("Total Latency", "0 s")

prompt = st.text_area(
    "Enter your prompt",
    placeholder="Explain asynchronous programming in Python.",
    height=150,
    max_chars=12000,
)

generate = st.button(
    "Generate Response",
    type="primary",
)

st.divider()
st.subheader("AI Response")

response_area = st.empty()
status_area = st.empty()


def update_metrics(data):
    ttft_metric.metric(
        "Time to First Token",
        f"{data.ttft_ms:.2f} ms",
    )

    speed_metric.metric(
        "Generation Speed",
        f"{data.tokens_per_second:.2f} t/s",
    )

    prompt_metric.metric(
        "Prompt Tokens",
        data.prompt_tokens,
    )

    completion_metric.metric(
        "Completion Tokens",
        data.completion_tokens,
    )

    total_metric.metric(
        "Total Tokens",
        data.total_tokens,
    )

    cost_metric.metric(
        "Execution Cost",
        f"${data.total_cost_usd:.6f}",
    )

    latency_metric.metric(
        "Total Latency",
        f"{data.latency_seconds:.2f} s",
    )

    usage_status.caption(
        "Estimated usage"
        if data.estimated
        else "Provider-reported token usage"
    )


if "gateway" not in st.session_state:
    st.session_state.gateway = UnifiedLLMGateway()

if "event_loop" not in st.session_state:
    st.session_state.event_loop = asyncio.new_event_loop()


async def generate_response():
    gateway = st.session_state.gateway
    full_response = ""

    try:
        status_area.info("Connecting to provider...")

        async for chunk in gateway.stream(
            prompt,
            model,
            temperature,
        ):
            if chunk.delta_text:
                full_response += chunk.delta_text
                response_area.markdown(full_response)
                status_area.info("Streaming response...")

            if chunk.telemetry:
                update_metrics(chunk.telemetry)

            if chunk.is_final:
                status_area.success("Generation completed.")

    except GatewayProviderError as error:
        status_area.error(str(error))

    except Exception:
        status_area.error(
            "An unexpected application error occurred."
        )



if generate:
    if not prompt.strip():
        status_area.warning("Please enter a prompt.")
    else:
        st.session_state.event_loop.run_until_complete(
            generate_response()
        )

st.divider()
st.caption(
    "AD Application Development | Khang The Do"
)


