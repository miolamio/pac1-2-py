# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

"""Multi-model provider abstraction.

Every provider returns an OpenAI-compatible message object so that
run_agent() and dispatch() work without changes.

Routing by MODEL_ID prefix:
    anthropic:claude-sonnet-4-6     → Anthropic Direct API
    zai/glm-5.1                     → Z.AI (OpenAI-compatible)
    minimax/MiniMax-M2.7            → MiniMax (OpenAI-compatible)
    kimi/kimi-k2.5                  → Moonshot (OpenAI-compatible)
    grok/grok-4-1-fast-reasoning    → xAI (OpenAI-compatible)
    local/qwen3-coder              → Self-hosted Qwen (OpenAI-compatible)
    oss/openai/gpt-oss-120b        → Self-hosted OSS 120B (OpenAI-compatible)
    anthropic/claude-sonnet-4.6     → OpenRouter (default, slash = openrouter)
"""

import json
import os
from types import SimpleNamespace

from openai import OpenAI


# ─── Provider configs ────────────────────────────────────────────────────────

PROVIDERS = {
    "openrouter": {
        "base_url_env": "OPENROUTER_BASE_URL",
        "base_url_default": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
    },
    "zai": {
        "base_url_env": "ZAI_BASE_URL",
        "base_url_default": "https://open.bigmodel.cn/api/paas/v4",
        "api_key_env": "ZAI_API_KEY",
    },
    "minimax": {
        "base_url_env": "MINIMAX_BASE_URL",
        "base_url_default": "https://api.minimaxi.chat/v1",
        "api_key_env": "MINIMAX_API_KEY",
    },
    "kimi": {
        "base_url_env": "KIMI_BASE_URL",
        "base_url_default": "https://api.kimi.com/coding/v1",
        "api_key_env": "KIMI_API_KEY",
    },
    "grok": {
        "base_url_env": "XAI_BASE_URL",
        "base_url_default": "https://api.x.ai/v1",
        "api_key_env": "XAI_API_KEY",
    },
    "local": {
        "base_url_env": "LOCAL_BASE_URL",
        "base_url_default": "http://100.86.0.125:8000/v1",
        "api_key_env": "LOCAL_API_KEY",
    },
    "oss": {
        "base_url_env": "OSS_BASE_URL",
        "base_url_default": "http://100.86.2.63:8000/v1",
        "api_key_env": "OSS_API_KEY",
    },
}


# ─── Resolver ────────────────────────────────────────────────────────────────

def resolve_provider(model_id):
    """Parse MODEL_ID and return (call_fn, model_name).

    call_fn(messages, tools, max_tokens) -> OpenAI-like message object.
    """
    # Anthropic Direct: prefix "anthropic:" (colon, not slash)
    if model_id.startswith("anthropic:"):
        model_name = model_id[len("anthropic:"):]
        return _make_anthropic_caller(model_name)

    # Named providers: "prefix/model"
    for prefix, cfg in PROVIDERS.items():
        if model_id.startswith(prefix + "/"):
            model_name = model_id[len(prefix) + 1:]
            base_url = os.environ.get(cfg["base_url_env"], cfg["base_url_default"])
            api_key = os.environ.get(cfg["api_key_env"], "")
            return _make_openai_caller(base_url, api_key, model_name)

    # Default: OpenRouter (any "org/model" format)
    cfg = PROVIDERS["openrouter"]
    base_url = os.environ.get(cfg["base_url_env"], cfg["base_url_default"])
    api_key = os.environ.get(cfg["api_key_env"], "")
    return _make_openai_caller(base_url, api_key, model_id)


# ─── OpenAI-compatible provider ──────────────────────────────────────────────

def _make_openai_caller(base_url, api_key, model_name):
    client = OpenAI(base_url=base_url, api_key=api_key)

    def call(messages, tools, max_tokens=16384):
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            tools=tools,
            max_tokens=max_tokens,
        )
        return response.choices[0].message

    return call


# ─── Anthropic Direct provider ───────────────────────────────────────────────

def _make_anthropic_caller(model_name):
    import anthropic
    client = anthropic.Anthropic(
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
    )

    def call(messages, tools, max_tokens=16384):
        # Convert OpenAI format → Anthropic format
        system_text, anthropic_msgs = _openai_to_anthropic_messages(messages)
        anthropic_tools = _openai_to_anthropic_tools(tools)

        response = client.messages.create(
            model=model_name,
            system=system_text,
            messages=anthropic_msgs,
            tools=anthropic_tools,
            max_tokens=max_tokens,
        )

        # Convert Anthropic response → OpenAI-like object
        return _anthropic_response_to_openai(response)

    return call


# ─── Format converters: OpenAI → Anthropic ───────────────────────────────────

def _openai_to_anthropic_tools(openai_tools):
    """Convert OpenAI tool defs to Anthropic format."""
    result = []
    for t in openai_tools:
        func = t["function"]
        result.append({
            "name": func["name"],
            "description": func.get("description", ""),
            "input_schema": func.get("parameters", {"type": "object", "properties": {}}),
        })
    return result


def _openai_to_anthropic_messages(openai_messages):
    """Convert OpenAI messages to Anthropic format.

    Returns (system_text, messages_list).
    Handles: system extraction, user/assistant alternation, tool_calls, tool results.
    """
    system_parts = []
    messages = []

    for msg in openai_messages:
        role = msg.get("role", "")

        if role == "system":
            system_parts.append(msg["content"])

        elif role == "user":
            _append_or_merge_user(messages, [{"type": "text", "text": msg["content"]}])

        elif role == "assistant":
            content_blocks = []
            if msg.get("content"):
                content_blocks.append({"type": "text", "text": msg["content"]})
            for tc in msg.get("tool_calls", []):
                func = tc["function"]
                try:
                    input_data = json.loads(func["arguments"])
                except (json.JSONDecodeError, TypeError):
                    input_data = {}
                content_blocks.append({
                    "type": "tool_use",
                    "id": tc["id"],
                    "name": func["name"],
                    "input": input_data,
                })
            if content_blocks:
                messages.append({"role": "assistant", "content": content_blocks})

        elif role == "tool":
            tool_result = {
                "type": "tool_result",
                "tool_use_id": msg["tool_call_id"],
                "content": msg.get("content", ""),
            }
            _append_or_merge_user(messages, [tool_result])

    return "\n\n".join(system_parts), messages


def _append_or_merge_user(messages, content_blocks):
    """Merge into last user message if possible (Anthropic requires alternation)."""
    if messages and messages[-1]["role"] == "user":
        messages[-1]["content"].extend(content_blocks)
    else:
        messages.append({"role": "user", "content": content_blocks})


# ─── Format converter: Anthropic → OpenAI-like ──────────────────────────────

def _anthropic_response_to_openai(response):
    """Convert Anthropic Messages response to OpenAI-like message object."""
    text_parts = []
    tool_calls = []

    for block in response.content:
        if block.type == "text":
            text_parts.append(block.text)
        elif block.type == "tool_use":
            tool_calls.append(SimpleNamespace(
                id=block.id,
                type="function",
                function=SimpleNamespace(
                    name=block.name,
                    arguments=json.dumps(block.input),
                ),
            ))

    content = "\n".join(text_parts) if text_parts else None
    return SimpleNamespace(
        content=content,
        tool_calls=tool_calls if tool_calls else None,
    )
