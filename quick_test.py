#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Minimal OpenAI-compatible connectivity check with exponential backoff on 429/5xx.
Requires: pip install openai
"""

import os
import sys
import time


def main() -> None:
    api_key = os.environ.get("LLM_API_KEY") or os.environ.get("AI526_API_KEY")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.ai526.com/v1")
    model = os.environ.get("DEFAULT_CHAT_MODEL", "deepseek-v4.1-flash-1017-198431-ad")

    if not api_key:
        print("Error: Please set LLM_API_KEY (or AI526_API_KEY) in your environment.", file=sys.stderr)
        sys.exit(1)

    try:
        from openai import OpenAI
    except ImportError:
        print("Error: 'openai' package not installed. Run: pip install openai", file=sys.stderr)
        sys.exit(1)

    client = OpenAI(api_key=api_key, base_url=base_url)

    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "Reply concisely."},
                    {"role": "user", "content": "Respond with 'OK' if this connection works."},
                ],
                temperature=0.0,
                max_tokens=32,
            )
            print("Reply:", resp.choices[0].message.content)
            print("Usage:", resp.usage)
            return
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status in (429, 500, 502, 503, 504) and attempt < max_retries:
                wait = 2 ** attempt
                print(f"Transient error ({status}), retrying in {wait}s...")
                time.sleep(wait)
                continue
            raise


if __name__ == "__main__":
    main()
