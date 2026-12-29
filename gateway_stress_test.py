"""
5-Test Production Stress & Acceptance Script for Dual-Protocol LLM Gateways.

Checks before routing production coding-agent traffic:
1. Streaming TTFB (Time-To-First-Byte) on /v1/chat/completions
2. 404 invalid model ID check (verify zero billing on 4xx failures)
3. Prompt Cache passthrough check (verify cached_tokens > 0 on repeat system prompt)
4. 429 / 5xx exponential backoff with jitter & Retry-After support
5. Native Anthropic /v1/messages dual-protocol connectivity check

Usage:
    pip install requests
    export API_BASE_URL="https://api.ai526.com/v1"
    export API_KEY="<your-api-key>"
    export OPENAI_MODEL="<copy-live-model-id-from-/models>"
    export ANTHROPIC_MODEL="<copy-live-claude-model-id-from-/models>"
    python gateway_stress_test.py
"""

import os
import time
import json
import random
import requests

BASE_URL = os.getenv("API_BASE_URL", "https://api.ai526.com/v1").rstrip("/")
API_KEY = os.getenv("API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "").strip()
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "").strip()

if not API_KEY or not OPENAI_MODEL or not ANTHROPIC_MODEL:
    raise RuntimeError(
        "Please set API_KEY, OPENAI_MODEL, and ANTHROPIC_MODEL via environment variables. "
        "Always copy live standard Model IDs from the gateway /models catalog."
    )


def test_1_ttfb_stream():
    """Test 1: Streaming Time-To-First-Byte (TTFB)."""
    url = f"{BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": OPENAI_MODEL,
        "stream": True,
        "max_tokens": 64,
        "messages": [{"role": "user", "content": "Explain HTTP 429 in one sentence."}],
    }
    t0 = time.perf_counter()
    first_token_ms = None
    with requests.post(url, headers=headers, json=payload, stream=True, timeout=30) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line or not raw_line.startswith("data: "):
                continue
            data_str = raw_line[6:].strip()
            if data_str == "[DONE]":
                break
            chunk = json.loads(data_str)
            delta = (chunk.get("choices") or [{}])[0].get("delta", {})
            if delta.get("content") and first_token_ms is None:
                first_token_ms = (time.perf_counter() - t0) * 1000
                break
    ttfb_str = f"{first_token_ms:.1f} ms" if first_token_ms is not None else "N/A (no content chunk)"
    print(f"[Test 1 - TTFB] model={OPENAI_MODEL} | ttfb={ttfb_str}")


def test_2_invalid_model_no_billing():
    """Test 2: Send invalid model ID to trigger 404 and confirm zero billing."""
    url = f"{BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "non-existent-model-id-qa-check",
        "messages": [{"role": "user", "content": "ping"}],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=15)
    print(f"[Test 2 - 404 Zero-Charge] status={resp.status_code} | Check console billing to verify 0 charge")


def test_3_prompt_cache_passthrough():
    """Test 3: Repeat a long system prompt twice and inspect cached_tokens in usage."""
    url = f"{BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    long_system_prompt = "You are a strict distributed systems architect. Follow these engineering rules:\n" + "\n".join(
        [f"Rule {i}: All production endpoints must enforce idempotency, timeouts, and structured logging." for i in range(1, 140)]
    )
    for round_idx in (1, 2):
        payload = {
            "model": OPENAI_MODEL,
            "max_tokens": 32,
            "messages": [
                {"role": "system", "content": long_system_prompt},
                {"role": "user", "content": f"Round {round_idx}: reply ACK only."},
            ],
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        usage = resp.json().get("usage", {})
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        print(
            f"[Test 3 - Prompt Cache] round={round_idx} | prompt_tokens={usage.get('prompt_tokens')} "
            f"| cached_tokens={cached}"
        )
        time.sleep(1.5)


def test_4_backoff_retry_on_429(max_retries=3):
    """Test 4: 429 / 5xx exponential backoff with jitter and Retry-After header support."""
    url = f"{BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": OPENAI_MODEL,
        "max_tokens": 16,
        "messages": [{"role": "user", "content": "Reply OK"}],
    }
    for attempt in range(1, max_retries + 1):
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            print(f"[Test 4 - Backoff Retry] succeeded on attempt {attempt} (HTTP 200)")
            return
        if resp.status_code in (429, 500, 502, 503, 504):
            retry_after = resp.headers.get("Retry-After")
            wait_sec = float(retry_after) if retry_after else (2 ** attempt) + random.uniform(0.1, 0.5)
            print(f"[Test 4 - Backoff Retry] got {resp.status_code}, waiting {wait_sec:.2f}s...")
            time.sleep(wait_sec)
        else:
            resp.raise_for_status()
    raise RuntimeError("Exceeded max_retries; check upstream gateway status page.")


def test_5_anthropic_protocol_check():
    """Test 5: Verify native Anthropic /v1/messages endpoint connectivity."""
    root_url = BASE_URL[:-3] if BASE_URL.endswith("/v1") else BASE_URL
    url = f"{root_url}/v1/messages"
    headers = {
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": ANTHROPIC_MODEL,
        "max_tokens": 32,
        "messages": [{"role": "user", "content": "Reply pong only."}],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    print(f"[Test 5 - Anthropic /v1/messages] model={ANTHROPIC_MODEL} | HTTP={resp.status_code}")
    if resp.status_code == 200:
        print(f"  -> usage={resp.json().get('usage')}")


if __name__ == "__main__":
    test_1_ttfb_stream()
    test_2_invalid_model_no_billing()
    test_3_prompt_cache_passthrough()
    test_4_backoff_retry_on_429()
    test_5_anthropic_protocol_check()
