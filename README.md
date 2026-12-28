# Dual-Protocol LLM Starter (OpenAI + Anthropic + Prompt Cache Cost Calculator)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-green.svg)](https://www.python.org/)

A minimal, production-ready starter toolkit for developers running **Claude Code**, **OpenClaw**, **WorkBuddy**, and custom **Python Agents** behind a unified dual-protocol API gateway (`OpenAI /v1/chat/completions` + `Anthropic /v1/messages`).

Includes:
- **`quick_test.py`**: Zero-bloat connectivity check with exponential backoff for `429` / `5xx` errors.
- **`cost_calculator.py`**: Offline CLI calculator comparing single-flagship vs. tiered routing with Prompt Cache read rates.
- **Verified Configuration Templates**: Ready-to-use configs for Claude Code, OpenClaw, and OpenAI/Anthropic SDKs.

---

## 1. Dual-Protocol Base URL Reference (Avoid Instant 404s)

The most common integration pitfall when connecting multi-protocol gateways is whether to include `/v1` in the Base URL:

| Client / Protocol | Endpoint | Base URL Format (Example: AI526) | Key Pitfall |
| :--- | :--- | :--- | :--- |
| **OpenAI SDK / OpenClaw / WorkBuddy** | `/v1/chat/completions` | `https://api.ai526.com/v1` | **Must include `/v1`** |
| **Claude Code / Anthropic SDK** | `/v1/messages` | `https://api.ai526.com` | **Do NOT append `/v1`** (SDK appends it automatically) |
| **Newer Codex CLI (`responses`)** | `/v1/responses` | *Check provider support first* | Not all gateways expose `/v1/responses` yet (AI526 currently focuses on `/v1/chat/completions` & `/v1/messages`) |

---

## 2. Quickstart

### Step 1: Clone & Configure Environment

```bash
git clone https://github.com/yuxiangyong730-alt/dual-protocol-llm-starter.git
cd dual-protocol-llm-starter
cp .env.example .env
```

Edit `.env` with your local API key (never commit `.env` to Git):

```env
OPENAI_BASE_URL=https://api.ai526.com/v1
ANTHROPIC_BASE_URL=https://api.ai526.com
LLM_API_KEY=sk-REPLACE_WITH_YOUR_KEY
DEFAULT_CHAT_MODEL=deepseek-v4.1-flash-1017-198431-ad
```

### Step 2: Run the Offline Prompt Cache Cost Calculator (No API Key Needed)

```bash
python cost_calculator.py
```

Example output comparing **All-Flagship** vs. **Tiered Routing (25% Claude Sonnet + 75% DeepSeek Flash)** over 22 workdays:

- Single flagship (`claude-sonnet-5-5-450023-yh`): `¥30.38/day` → **`¥668.36/month`**
- Tiered routing (25% Sonnet + 75% `deepseek-v4.1-flash-1017-198431-ad`): `¥11.25/day` → **`¥247.48/month` (-62.97%)**

### Step 3: Run Live Connectivity Test

```bash
pip install openai
python quick_test.py
```

---

## 3. Claude Code Configuration (`~/.claude/settings.json`)

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.ai526.com",
    "ANTHROPIC_AUTH_TOKEN": "sk-REPLACE_WITH_YOUR_KEY",
    "ANTHROPIC_MODEL": "claude-sonnet-5-5-450023-yh",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"
  }
}
```

Or via shell environment variables:

```bash
export ANTHROPIC_BASE_URL="https://api.ai526.com"
export ANTHROPIC_AUTH_TOKEN="$LLM_API_KEY"
export ANTHROPIC_MODEL="claude-sonnet-5-5-450023-yh"
claude
```

---

## 4. Reference Model IDs & Observed Rates (Example: AI526)

Always copy exact lowercase Model IDs (including provider channel suffixes) from your gateway's model catalog to avoid `model_not_found` errors:

| Workload | Verified Model ID | Input (/1M) | Output (/1M) | Cache Read (/1M) |
| :--- | :--- | :---: | :---: | :---: |
| High-frequency tasks & cleanup | `deepseek-v4.1-flash-1017-198431-ad` | ¥1.20 | ¥4.80 | ¥0.024 |
| Lightweight routing & extraction | `gpt-6.2-sol-864722-yh` | ¥1.00 | ¥5.00 | ¥0.041 |
| Complex coding & architecture | `claude-sonnet-5-5-450023-yh` | ¥6.20 | ¥31.00 | ¥0.31 |

*Verified documentation & live status reference: [AI526 API Docs](https://www.ai526.com/docs/api) · [Model Catalog](https://www.ai526.com/models) · [Status](https://www.ai526.com/status)*

---

## 5. Common Troubleshooting

| Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `401 Unauthorized` | Invalid key, extra spaces, or terminal not reloaded | Re-copy key without whitespace and restart shell |
| `404 Not Found` | Trailing `/v1` on `ANTHROPIC_BASE_URL`, or missing `/v1` on OpenAI URL | Use `https://api.ai526.com` for Claude Code; `https://api.ai526.com/v1` for OpenAI SDK |
| `model_not_found` | Display name used instead of canonical Model ID | Copy exact lowercase Model ID from `/models` |
| `429 Too Many Requests` | Rate limit reached or insufficient balance | Use exponential backoff retry (built into `quick_test.py`) |

## License

MIT License. See [LICENSE](LICENSE) for details.
