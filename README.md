# Multi-Provider Async LLM Gateway

**Author:** Khang The Do
**Course:** AD331
**Project:** Multi-Provider Async LLM Gateway and Real-Time Telemetry Engine

## Overview

This application provides a unified asynchronous interface
for OpenAI and Anthropic language models. Users can select
a provider, choose a model, enter a prompt, and receive
streaming responses with real-time performance telemetry.

## Architecture

```mermaid
flowchart TD
    A[Streamlit User Interface] --> B[Unified LLM Gateway]
    B --> C[Async OpenAI Client]
    B --> D[Async Anthropic Client]
    C --> E[OpenAI API]
    D --> F[Anthropic API]
    C --> G[Normalized StreamChunk]
    D --> G
    G --> H[Pydantic Validation]
    H --> I[Telemetry and Cost Calculation]
    I --> A
```

## Features

- Unified asynchronous streaming interface
- OpenAI and Anthropic provider integration
- Pydantic response schemas
- Real-time response generation
- Time to first token in milliseconds
- Generation speed in tokens per second
- Prompt, completion, and total token counts
- Cost calculations to six decimal places
- Provider-reported final token usage
- Authentication and rate-limit error handling
- API credential redaction
- Automated tests
- Docker deployment configuration

## Project Structure

    src/
        app.py
        gateway.py
        schemas.py
        pricing.py
    tests/
        test_gateway.py
        test_security.py
    audit/
    ai_prompt_log.md
    Dockerfile
    docker-compose.yml
    .dockerignore
    .env.example
    pyproject.toml
    uv.lock

## Requirements

- Python 3.12 or later
- uv package manager
- OpenAI API key
- Anthropic API key
- Docker Desktop for container deployment

## Installation

Install project dependencies:

    uv sync --locked

Create the environment configuration on Windows:

    Copy-Item .env.example .env

On Linux or macOS:

    cp .env.example .env

Open .env and replace the placeholders with valid API keys.

Never commit the .env file to GitHub.

## Run Locally

    uv run python -m streamlit run src/app.py

Open http://localhost:8501 in a browser.

Select a provider and model, enter a prompt, and click
Generate Response.

## Unified Gateway Interface

The UnifiedLLMGateway exposes the following asynchronous
streaming interface:

    gateway.stream(prompt, model, temperature=0.7)

Each normalized StreamChunk contains:

- delta_text
- provider
- model
- is_final
- telemetry

The final chunk includes provider-reported usage when
available.

## Model Pricing

Configured standard prices in USD per million tokens:

| Model | Input | Output | Live tested |
|---|---:|---:|---|
| gpt-4o-mini | $0.15 | $0.60 | Yes |
| gpt-4o | $2.50 | $10.00 | No |
| claude-haiku-4-5-20251001 | $1.00 | $5.00 | Yes |
| claude-sonnet-4-6 | $3.00 | $15.00 | No |

Pricing sources:

- https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true
- https://platform.claude.com/docs/en/about-claude/pricing

Prices are configurable in src/pricing.py.
OpenAI standard pricing verified on December 12, 2026. GPT-4o and GPT-4o mini are deprecated models.

Cost formula:

    cost = (input_tokens * input_price
          + output_tokens * output_price) / 1000000

Intermediate token counts are estimates. Final costs use
provider-reported token counts when available. Actual
billing may differ due to provider-specific pricing rules.

## Automated Testing

Run:

    uv run pytest -v

Valid API credentials are required for live integration tests.

Verified result on December 12, 2026:

    10 passed in 10.48 seconds

Tests cover normalized streaming, final telemetry,
tokenizer agreement, pricing, invalid token counts,
missing credentials, malformed credentials, and
secret redaction.

## Docker Deployment

Start Docker Desktop and ensure its engine is running.

Build and launch:

    docker compose up --build -d

Open:

    http://localhost:8501

View application logs:

    docker compose logs -f

Run tests inside the container:

    docker compose exec gateway python -m pytest -v

Stop the application:

    docker compose down

Docker configuration has been prepared. Container
execution remains pending because of a Windows
Docker engine startup problem.

## Security

API credentials are stored in environment variables.
The .env file is excluded from Git and Docker builds.
Provider errors are converted into controlled error messages
to avoid exposing sensitive credentials.

## AI-Assisted Development Audit

AI assistance was used to generate and refine the initial
implementation. The original draft was preserved for review.

Identified issues included:

- Inefficient provider client lifecycle
- Insufficient intermediate telemetry
- Missing typed error handling
- Incomplete token counting
- Unsupported Anthropic streaming temperature argument

The Anthropic streaming issue was reproduced through an
isolated SDK test and corrected by removing the unsupported
argument.

See ai_prompt_log.md and the audit directory for details.

## Known Limitations

- Anthropic streaming does not accept the temperature
  argument in the installed SDK.
- Intermediate Anthropic token counts are approximate.
- The tokenizer test measures agreement with tiktoken,
  rather than independent provider token accuracy.
- Only GPT-4o mini and Claude Haiku 4.5 have been
  verified through live integration tests.
- Provider clients are reused within each Streamlit session. Explicit cleanup on session disconnect is not implemented.
- Docker execution is pending verification.

## Demonstration

Both providers have been successfully demonstrated through
the local Streamlit interface.

Video link: https://youtu.be/ZUewBSqpHsY



## Live Cloud Deployment

Application URL: https://khang-llm-gateway.streamlit.app

Hosting: Streamlit Community Cloud
Python version: 3.12
Deployment verified: December 12, 2026

Both OpenAI GPT-4o mini and Anthropic Claude Haiku 4.5 successfully generated responses with live telemetry in the cloud environment.

Cloud deployment is the selected deployment method. Docker configuration is included as an alternative but was not verified due to Windows WSL2 virtualization errors.

API credentials are configured through Streamlit Secrets and are not committed to GitHub.

## Video Demonstration

Student: Khang The Do

YouTube: https://youtu.be/ZUewBSqpHsY

Duration: 5 minutes 22 seconds

The video demonstrates the project architecture, AI audit, OpenAI and Anthropic streaming, real-time telemetry, error handling, and automated testing.


