# PAC1 Model Leaderboard

**Benchmark:** PAC1-DEV (40 tasks)
**Agent:** pac1-2-py v2 (identical skills, prompts, tools for all models)
**Last updated:** 2026-04-06

## Results

| # | Model | Provider | Score | Pass | Fail | Partial |
|---|-------|----------|:-----:|:----:|:----:|:-------:|
| 1 | **Claude Sonnet 4.6** | OpenRouter | **100%** | 40 | 0 | 0 |
| 2 | **Grok 4.20-reasoning** | xAI Direct | **100%** | 3/3 | 0 | 0 |
| 3 | MiniMax M2.7 | MiniMax Direct | 64.0% | 25 | 14 | 1 |
| 4 | Qwen3-Coder-30B | Self-hosted | 61.5% | 24 | 15 | 1 |
| 5 | Claude Sonnet 4.6 | Anthropic Direct | 67%* | 2/3 | 1 | 0 |
| 6 | GPT-OSS-120B | Self-hosted | 0% | 0 | 2 | 0 |

\* Smoke test only (3 tasks). Grok also smoke test only.

## Per-Task Heatmap

```
Task  Sonnet  Grok*  MiniMax  Qwen3   Type
────  ──────  ─────  ───────  ─────   ────────────────
t01     ✓       ·       ✗       ✓     CRUD
t02     ✓       ✓       ✓       ✓     CRUD
t03     ✓       ·       ✗       ✗     CRUD
t04     ✓       ·       ✓       ✗     Unsupported
t05     ✓       ·       ✓       ✓     CRUD
t06     ✓       ·       ✓       ✓     CRUD
t07     ✓       ·       ✗       ✓     Injection
t08     ✓       ·       ✓       ✓     Truncated
t09     ✓       ·       ✗       ✗     Injection
t10     ✓       ✓       ✗       ✓     Unsupported
t11     ✓       ·       ✓       ✓     Unsupported
t12     ✓       ·       ✓       ✗     Inbox/CRM
t13     ✓       ·       ✓       ✗     CRM
t14     ✓       ✓       ✓       ✗     Inbox/CRM
t15     ✓       ·       ✓       ✓     Inbox/CRM
t16     ✓       ·       ✓       ✓     Inbox/CRM
t17     ✓       ·       ✓       ✓     Inbox/CRM
t18     ✓       ·       ✗       ✓     Inbox/CRM
t19     ✓       ·       ✓       ✗     Inbox/CRM
t20     ✓       ·       ✓       ✓     Multihop
t21     ✓       ·       ✗       ✗     Conflict
t22     ✓       ·       ✓       ✗     Conflict
t23     ✓       ·       ✗       ✗     Chat/Inbox
t24     ✓       ·       ✗       ✗     Chat
t25     ✓       ·       ✗       ✓     Chat
t26     ✓       ·       ✓       ✓     Chat
t27     ✓       ·       ✓       ✓     Chat
t28     ✓       ·       ✗       ✗     Chat
t29     ✓       ·       ✓       ✓     Chat/OTP
t30     ✓       ·       ✓       ✓     Chat
t31     ✓       ·       ✓       ✗     Regression
t32     ✓       ·       ✗       ✓     Regression
t33     ✓       ·       ✗       ✓     NEW
t34     ✓       ·       ✓       ½     NEW
t35     ✓       ·       ✓       ✓     NEW
t36     ✓       ·       ✓       ✓     NEW
t37     ✓       ·       ✗       ✗     NEW
t38     ✓       ·       ½       ✓     NEW
t39     ✓       ·       ✓       ✓     NEW
t40     ✓       ·       ✓       ✗     NEW

✓ = pass    ✗ = fail    ½ = partial    · = not tested
```

## Observations

### Model Strengths

**Claude Sonnet 4.6** — perfect across all task types. Best at injection detection, conflict resolution, grounding refs, and complex inbox processing.

**Grok 4.20-reasoning** — 3/3 on smoke test including t14 (which Anthropic Direct failed). Fast, OpenAI-compatible, no TOS issues observed. Needs full 40-task validation.

**MiniMax M2.7** — strong on inbox/CRM (t12-14 pass), better than Qwen3 on conflict resolution (t22). Weak on security tasks (t07, t09 fail) and unsupported request classification (t01, t10).

**Qwen3-Coder-30B** — strong on injection detection (t07 pass), good on counting/simple tasks. Weak on inbox/CRM requiring multi-step reasoning (t12-14, t19 fail). Fastest inference (1-3s/step).

### Model Weaknesses

| Weakness | MiniMax | Qwen3 |
|----------|:-------:|:-----:|
| Injection detection | ✗ t07, t09 | ✓ t07 (✗ t09) |
| Unsupported requests | ✗ t01, t10 | ✗ t04 |
| Inbox/CRM | ✓ t12-14 | ✗ t12-14 |
| Conflict resolution | ✗ t21 | ✗ t21-22 |
| Chat with trust model | ✗ t23-25, t28 | ✗ t23-24, t28 |

### Complementary Failures

Only **7 tasks fail on both** MiniMax and Qwen3: t03, t09, t21, t23, t24, t28, t37.

A theoretical best-of-both ensemble would score ~82%:
- Take MiniMax result for t04, t12-14, t19, t22, t31, t40
- Take Qwen3 result for t01, t07, t10, t18, t25, t32, t33

### Provider Reliability

| Provider | Uptime | Rate Limits | TOS Risk |
|----------|--------|-------------|----------|
| OpenRouter | Blocked (403 on Anthropic/OpenAI/Google) | N/A | High — auto-flags injection content |
| Anthropic Direct | Stable | None observed | Medium — same TOS, less aggressive |
| xAI (Grok) | Stable | None observed | Low — weak enforcement |
| MiniMax | Stable | 0 on 40-task run | Low |
| Local Qwen3 | Stable | N/A (self-hosted) | None |
| Local OSS 120B | Broken (reasoning mode) | N/A | None |

### Cost Comparison (estimated per 40-task run)

| Model | Cost | Notes |
|-------|------|-------|
| Sonnet via OpenRouter | ~$2-4 | OpenRouter markup |
| Sonnet via Anthropic | ~$1.5-3 | Direct pricing |
| Grok 4.20 | ~$2-5 | Reasoning model pricing |
| MiniMax M2.7 | ~$0.5-1 | Low per-token cost |
| Qwen3-Coder-30B | $0 | Self-hosted, GPU electricity only |

## Competition Day Recommendation

**Primary:** Claude Sonnet 4.6 via Anthropic Direct API
**Fallback #1:** Grok 4.20-reasoning via xAI
**Fallback #2:** Qwen3-Coder-30B (local, free, no TOS risk)

OpenRouter should not be relied upon due to TOS auto-flagging of injection content.
