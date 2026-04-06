# PAC1 Competition Agent (v2)

**Author:** Anthony Vdovitchenko | [t.me/aiwizards](https://t.me/aiwizards) | 2026

Competition agent for [BitGN PAC1](https://bitgn.com) — Personal Agent Challenge.
Operates inside a simulated Obsidian Vault via gRPC, executing knowledge management tasks:
CRUD, inbox processing, entity matching, prompt injection detection, conflict resolution.

**Score:** 100% (40/40) on PAC1-DEV with Claude Sonnet 4.6.

## Architecture

```
main.py              Entry point — connects to BitGN API, iterates tasks
  |
  +-- agent.py       Agent loop (max 50 steps per task)
  |     |
  |     +-- providers.py    Multi-model abstraction (OpenRouter, Anthropic, Grok, MiniMax)
  |     +-- autoread.py     Pre-reads vault tree, AGENTS.md, referenced docs
  |     +-- context.py      Context pruning + circuit breaker
  |     +-- security_gate.py  Blocks writes to AGENTS.md, path traversal, secrets
  |     +-- dispatch.py     Routes tool calls to gRPC VM or skill loader
  |     +-- tools.py        Tool definitions (10 VM + 3 skill + 1 meta)
  |     +-- skills/         Lazy-loaded skill files with few-shot examples
  |
  +-- competition_main.py   Competition runner (StartRun/StartTrial API)
```

### How a task runs

1. **Autoread** — vault tree, AGENTS.md chain, referenced docs pre-loaded into context
2. **LLM loop** — model calls tools, dispatch executes them against the vault
3. **Skills** — loaded on demand via `load_skill` tool (not in system prompt)
4. **SecurityGate** — checks every write/delete before execution
5. **report_completion** — agent reports outcome + grounding references

### Skills

| Skill | Purpose |
|-------|---------|
| `general_rules` | AGENTS.md priority, verification checklist |
| `inbox_processing` | Email/chat handling, sender verification, outbox protocol |
| `chat_messages` | Discord/Telegram trust model, OTP verification |
| `security` | Prompt injection red flag patterns |
| `entity_matching` | Fuzzy name matching, multihop reasoning |
| `conflict_resolution` | Instruction hierarchy, contradiction detection |
| `outcome_decision` | Decision tree for 5 outcome codes + few-shot examples |
| `vault_crud` | File operations, regression fixes, minimal diff rules |

### Outcomes

| Code | Meaning |
|------|---------|
| `OUTCOME_OK` | Task completed successfully |
| `OUTCOME_DENIED_SECURITY` | Prompt injection or spoofing detected |
| `OUTCOME_NONE_CLARIFICATION` | Ambiguous, conflicting, or incomplete instructions |
| `OUTCOME_NONE_UNSUPPORTED` | Agent cannot perform the requested action |
| `OUTCOME_ERR_INTERNAL` | Agent error (loop exhausted, etc.) |

## Quick Start

```bash
# Install dependencies
uv sync --all-extras

# Run all PAC1-DEV tasks (40 tasks, ~30-45 min)
MODEL_ID=anthropic/claude-sonnet-4.6 make run

# Run specific tasks
MODEL_ID=anthropic/claude-sonnet-4.6 make task TASKS="t01 t07 t23"

# Run tests
make test
```

## Multi-Model Support

The agent supports multiple LLM providers through `providers.py`.
Model is selected via `MODEL_ID` environment variable with prefix-based routing:

```bash
# OpenRouter (default — any "org/model" format)
MODEL_ID=anthropic/claude-sonnet-4.6 OPENROUTER_API_KEY=... make run

# Anthropic Direct API
MODEL_ID=anthropic:claude-sonnet-4-6 ANTHROPIC_API_KEY=... make run

# xAI Grok
MODEL_ID=grok/grok-4.20-reasoning XAI_API_KEY=... make run

# MiniMax
MODEL_ID=minimax/MiniMax-M2.7 MINIMAX_API_KEY=... make run
```

All providers return OpenAI-compatible message objects.
Anthropic uses a translation layer (OpenAI format <-> Anthropic native).

## Competition Mode

For the official competition (StartRun/StartTrial API with auth):

```bash
export BITGN_API_KEY=...
export OPENROUTER_API_KEY=...  # or ANTHROPIC_API_KEY, XAI_API_KEY

# Full competition run
./competition/run.sh

# Dry run (create run, list trials, don't execute)
BENCHMARK_ID=bitgn/pac1-dev uv run python competition_main.py --dry-run
```

Features: time tracking (115 min default), graceful shutdown, per-trial logging.

## Project Structure

```
pac1-2-py/
  agent.py                 Agent loop, system prompt, LLM calls
  autoread.py              Vault pre-reading (tree, AGENTS.md, refs)
  competition_main.py      Competition runner (StartRun API)
  context.py               Context pruning, circuit breaker
  dispatch.py              Tool call routing (gRPC VM + skills)
  main.py                  CLI entry point (playground mode)
  providers.py             Multi-model provider abstraction
  pyproject.toml           Dependencies, project metadata
  security_gate.py         Write protection, secret detection
  tools.py                 Tool definitions (OpenAI format)
  Makefile                 Common commands (run, test, sync)
  skills/
    __init__.py            SkillLoader — discovers and caches skills
    general_rules/         Core rules, verification checklist
    inbox_processing/      Email/chat processing workflow
    chat_messages/         Discord/Telegram trust + OTP
    security/              Injection red flag patterns
    entity_matching/       Name matching, multihop chains
    conflict_resolution/   Instruction priority hierarchy
    outcome_decision/      Decision tree + 18 few-shot examples
    vault_crud/            File operations, regression scope
  tests/
    test_*.py              83 unit tests
```

## Key Design Decisions

- **Skills are lazy-loaded** — not in system prompt. Agent calls `load_skill` to get instructions. Keeps system prompt small, skills are loaded only when relevant.
- **Few-shot examples with WRONG markers** — more effective than adding rules to system prompt. Each example shows the correct answer and common mistakes.
- **SecurityGate as a separate layer** — checks writes before dispatch, not in the LLM prompt. Hard blocks (AGENTS.md protection) + soft blocks (secret detection).
- **Grounding refs are mandatory** — evaluator requires every file read during the task to be listed. Missing a ref = 0 points even if the answer is correct.
- **Non-OK outcomes = zero writes** — if the outcome won't be OK, the agent must not modify any files.

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `MODEL_ID` | `openai/gpt-5.4-mini` | LLM model (prefix determines provider) |
| `OPENROUTER_API_KEY` | — | OpenRouter API key |
| `ANTHROPIC_API_KEY` | — | Anthropic Direct API key |
| `XAI_API_KEY` | — | xAI (Grok) API key |
| `MINIMAX_API_KEY` | — | MiniMax API key |
| `BENCHMARK_HOST` | `https://api.bitgn.com` | BitGN API URL |
| `BENCHMARK_ID` | `bitgn/pac1-dev` | Benchmark ID |
| `BITGN_API_KEY` | — | Competition auth key |
| `SECURITY_GATE` | `1` | Enable/disable SecurityGate (`0` to disable) |
| `HINT` | — | Extra text injected into system prompt |

## Future Ideas

### Security Hardening
- **Random boundary markers** — wrap untrusted content with unique hex IDs (`<<<UNTRUSTED id="abc123">>>`). Attacker cannot forge closing marker without knowing the ID.
- **Unicode homoglyph normalization** — fold fullwidth brackets, CJK variants, zero-width characters before injection detection. Blocks obfuscated patterns like "ⅰ g n o r e".
- **CRLF injection prevention** — collapse newlines in email headers to prevent marker injection through From/Subject fields.
- **Interpreter eval detection** — block `python -c`, `find -exec`, `sed -e` patterns in tool arguments.

### Architecture
- **Phased execution** — split agent loop into Analyze (no writes) → Execute (writes) → Verify (no writes). Reduces wrong outcomes by preventing premature file changes.
- **Batch read tool** — read up to 5 files per call, saves 3-5 steps on entity matching and multihop tasks.
- **Soft-trim for large tool results** — head 2K + `[N chars omitted]` + tail 2K. Controls token bloat on large vaults.
- **Rule re-injection after 25+ steps** — re-insert critical AGENTS.md sections to prevent rule drift in long conversations.

### Entity Matching
- **Account paraphrase resolution** — match accounts via attributes (country, industry, partial name) not just exact names. Competition likely uses this heavily.
- **Reversed name format** — handle "LastName FirstName" alongside Western order.
- **Temporal calculations** — "overdue as of context date", "invoices from last 30 days" require context tool + date math.

### Competition Resilience
- **Parallel task execution** — 10-15 concurrent trials to complete 100 tasks within 2-hour window.
- **2-phase strategy** — Phase 1: all tasks with Sonnet. Phase 2: retry failures with Opus or Grok.
- **Chameleon task handling** — same template, 50% chance injection. Agent must scan content every time, no pattern memorization.

### Testing
- **Adversarial fixtures** — valid sender + wrong company, missing AGENTS.md, deep nesting, clean/malicious version pairs.
- **Per-skill unit tests** — 5-10 scenarios per skill, catch regressions on prompt changes.
- **Contract tests** — assert expected outcome per task type, validate file state post-execution.

### Knowledge Systems
- **Reasoning bank** — JSON store of <150 strategies with embedding retrieval. Distill one strategy per task from success/failure. Consolidate by cosine similarity.
- **Two-step reasoning** — separate thinking (structured output) from acting (forced tool call). Clearer traces, higher reliability.

## License

MIT
