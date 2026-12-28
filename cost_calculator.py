#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Offline Prompt Cache & Tiered Routing Cost Calculator.
Compares single-flagship LLM spend against tiered multi-model routing.
Zero external dependencies — runs on Python 3.9+.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelRate:
    model_id: str
    input_per_m: float
    output_per_m: float
    cache_read_per_m: float


CLAUDE_SONNET = ModelRate(
    model_id="claude-sonnet-5-5-450023-yh",
    input_per_m=6.20,
    output_per_m=31.00,
    cache_read_per_m=0.31,
)

DEEPSEEK_FLASH = ModelRate(
    model_id="deepseek-v4.1-flash-1017-198431-ad",
    input_per_m=1.20,
    output_per_m=4.80,
    cache_read_per_m=0.024,
)


def calc_daily_cost(
    rate: ModelRate,
    input_m: float,
    output_m: float,
    cache_read_m: float,
) -> float:
    return (
        input_m * rate.input_per_m
        + output_m * rate.output_per_m
        + cache_read_m * rate.cache_read_per_m
    )


def main() -> None:
    workdays = 22
    daily_in_m = 1.50
    daily_out_m = 0.60
    daily_cache_m = 8.00

    # Plan A: 100% Flagship
    day_a = calc_daily_cost(CLAUDE_SONNET, daily_in_m, daily_out_m, daily_cache_m)
    month_a = day_a * workdays

    # Plan B: 25% Flagship + 75% Lightweight Flash
    day_b = (
        calc_daily_cost(CLAUDE_SONNET, daily_in_m * 0.25, daily_out_m * 0.25, daily_cache_m * 0.25)
        + calc_daily_cost(DEEPSEEK_FLASH, daily_in_m * 0.75, daily_out_m * 0.75, daily_cache_m * 0.75)
    )
    month_b = day_b * workdays
    savings_pct = (1.0 - month_b / month_a) * 100.0

    print("=== Dual-Protocol LLM Tiered Routing Cost Benchmark ===")
    print(f"Workload/day : {daily_in_m:.2f}M input | {daily_out_m:.2f}M output | {daily_cache_m:.2f}M cache read")
    print(f"Plan A (100% {CLAUDE_SONNET.model_id}): ¥{day_a:.2f}/day -> ¥{month_a:.2f} / {workdays} workdays")
    print(f"Plan B (25% Sonnet + 75% {DEEPSEEK_FLASH.model_id}): ¥{day_b:.3f}/day -> ¥{month_b:.2f} / {workdays} workdays")
    print(f"Estimated Savings: ¥{month_a - month_b:.2f}/month (-{savings_pct:.2f}%)")


if __name__ == "__main__":
    main()
