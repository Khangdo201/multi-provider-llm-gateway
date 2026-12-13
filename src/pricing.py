from decimal import Decimal

PRICING = {
    "gpt-4o-mini": (Decimal("0.15"), Decimal("0.60")),
    "gpt-4o": (Decimal("2.50"), Decimal("10.00")),
    "claude-sonnet-4-6": (
        Decimal("3.00"), Decimal("15.00")
    ),
    "claude-haiku-4-5-20251001": (
        Decimal("1.00"), Decimal("5.00")
    ),
}


def calculate_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    if model not in PRICING:
        raise ValueError("Unsupported model")

    if prompt_tokens < 0 or completion_tokens < 0:
        raise ValueError("Token counts cannot be negative")

    input_price, output_price = PRICING[model]

    cost = (
        Decimal(prompt_tokens) * input_price
        + Decimal(completion_tokens) * output_price
    ) / Decimal("1000000")

    return float(round(cost, 6))

