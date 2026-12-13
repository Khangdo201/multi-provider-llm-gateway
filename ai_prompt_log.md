# AI Prompt and Code Audit Log

## Student Information
- Name: Khang The Do
- Project: Multi-Provider Async LLM Gateway
- AI Tool: ChatGPT
- Date: December 12, 2026

## Initial AI Generation

The assignment requirements were provided to ChatGPT.
I asked ChatGPT to help implement the project step by step.

The initial implementation was generated based on these requirements:

- Python 3.11 or newer.
- Pydantic v2 data models.
- OpenAI and Anthropic asynchronous SDKs.
- UnifiedLLMGateway with an AsyncGenerator.
- Normalized StreamChunk objects.
- Token counting, latency, TTFT, throughput, and cost.
- Secure API credential management.

## Initial Draft Preservation

The original AI-generated files are preserved in:

- audit/initial_draft/gateway.py
- audit/initial_draft/schemas.py
- audit/initial_draft/pricing.py

## Initial Verification

- Python version: 3.12.2
- Dependency installation: Successful
- Python compilation: Passed
- Gateway import: Passed
- Pydantic import: Passed
- OpenAI import: Passed
- Anthropic import: Passed
- Dotenv import: Passed

## Code Audit

The following issues were identified during the initial
AI-assisted review:

1. API clients are recreated for every request.
2. Custom exception handling is missing.
3. Telemetry is only available after streaming finishes.
4. Local tokenizer verification is missing.
5. Unsupported models are not explicitly rejected.
6. Client resource cleanup is missing.

Manual verification, refactoring, and automated testing
will be documented in the following sections.

## Runtime Audit and Anthropic Streaming Fix

Date: December 12, 2026

### Observed AI-generated implementation error

The OpenAI provider streamed successfully, but the Anthropic
provider returned a generic provider request error.

A direct non-streaming Anthropic request succeeded, confirming
that authentication, billing, and model access were working.

Further isolated testing revealed:

TypeError: AsyncMessages.stream() got an unexpected
keyword argument 'temperature'

### Original code

    async with client.messages.stream(
        model=model,
        max_tokens=1024,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    ) as response:

### Corrected code

    async with client.messages.stream(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    ) as response:

The unsupported temperature argument was removed.
The previous implementation was preserved in
audit/gateway_before_streaming_fix.py.

### Verification

Both providers successfully generated responses using
the same prompt through the Streamlit interface.

OpenAI GPT-4o mini:
- TTFT: 1996.72 ms
- Generation speed: 89.85 tokens/second
- Prompt tokens: 17
- Completion tokens: 117

Anthropic Claude Haiku 4.5:
- TTFT: 568.59 ms
- Generation speed: 99.44 tokens/second
- Prompt tokens: 21
- Completion tokens: 148

These measurements represent individual requests,
not a comprehensive performance benchmark.

### Automated Test Results

Command: uv run --no-sync pytest -v

Result: 10 passed in 15.12 seconds.

Tests verified:
- Normalized streaming from both providers
- Final telemetry and provider usage
- Tokenizer agreement with tiktoken
- Pricing calculations
- Negative token validation
- Missing and malformed API credentials
- Secret redaction

The implementation and tests were developed with AI
assistance and verified through local execution.

### Remaining Limitations

The installed Anthropic streaming SDK does not accept
the temperature argument. The interface must communicate
this limitation.

Tokenizer agreement does not independently establish
accuracy against provider-reported token usage.

## Final Implementation Verification

The final interface was updated to reuse the gateway and
asynchronous event loop within each Streamlit session.

Before:
    gateway = UnifiedLLMGateway()
    asyncio.run(generate_response())

After:
    gateway = st.session_state.gateway
    st.session_state.event_loop.run_until_complete(
        generate_response()
    )

This change avoids creating a new provider client for
every generation within the same session.

The Anthropic temperature slider was also disabled to
prevent users from selecting an unsupported setting.

Manual verification:
- Repeated OpenAI generation completed.
- Repeated Anthropic generation completed.
- Anthropic temperature control disabled.

Final automated test results:
- Date: December 12, 2026
- Tests passed: 10
- Tests failed: 0
- Execution time: 10.48 seconds

Remaining limitation:
Explicit provider cleanup when a browser session
disconnects is not implemented.
