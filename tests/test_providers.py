# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

"""Tests for providers.py — provider resolution and format translation."""

import json
import os
from types import SimpleNamespace

import pytest

from providers import (
    _anthropic_response_to_openai,
    _openai_to_anthropic_messages,
    _openai_to_anthropic_tools,
    resolve_provider,
)


class TestResolveProvider:
    """Test that MODEL_ID prefixes route to correct providers."""

    def test_openrouter_default(self):
        """Slash-containing IDs go to OpenRouter."""
        fn = resolve_provider("anthropic/claude-sonnet-4.6")
        assert callable(fn)

    def test_anthropic_direct(self):
        """anthropic: prefix routes to Anthropic Direct."""
        fn = resolve_provider("anthropic:claude-sonnet-4-6")
        assert callable(fn)

    def test_grok_prefix(self):
        fn = resolve_provider("grok/grok-4-1-fast-reasoning")
        assert callable(fn)

    def test_zai_prefix(self):
        fn = resolve_provider("zai/glm-5.1")
        assert callable(fn)

    def test_kimi_prefix(self):
        fn = resolve_provider("kimi/kimi-k2.5")
        assert callable(fn)

    def test_minimax_prefix(self):
        fn = resolve_provider("minimax/MiniMax-M2.7")
        assert callable(fn)

    def test_unknown_slash_goes_to_openrouter(self):
        """Any org/model format defaults to OpenRouter."""
        fn = resolve_provider("some-org/some-model")
        assert callable(fn)


class TestToolConversion:
    """Test OpenAI → Anthropic tool format conversion."""

    def test_basic_tool(self):
        openai_tools = [
            {
                "type": "function",
                "function": {
                    "name": "read",
                    "description": "Read a file",
                    "parameters": {
                        "type": "object",
                        "properties": {"path": {"type": "string"}},
                        "required": ["path"],
                    },
                },
            }
        ]
        result = _openai_to_anthropic_tools(openai_tools)
        assert len(result) == 1
        assert result[0]["name"] == "read"
        assert result[0]["description"] == "Read a file"
        assert result[0]["input_schema"]["type"] == "object"
        assert "path" in result[0]["input_schema"]["properties"]

    def test_multiple_tools(self):
        tools = [
            {"type": "function", "function": {"name": "read", "description": "Read", "parameters": {"type": "object", "properties": {}}}},
            {"type": "function", "function": {"name": "write", "description": "Write", "parameters": {"type": "object", "properties": {}}}},
        ]
        result = _openai_to_anthropic_tools(tools)
        assert len(result) == 2
        assert result[0]["name"] == "read"
        assert result[1]["name"] == "write"


class TestMessageConversion:
    """Test OpenAI → Anthropic message format conversion."""

    def test_system_extracted(self):
        messages = [
            {"role": "system", "content": "You are a helper."},
            {"role": "user", "content": "Hello"},
        ]
        system, msgs = _openai_to_anthropic_messages(messages)
        assert system == "You are a helper."
        assert len(msgs) == 1
        assert msgs[0]["role"] == "user"

    def test_user_message(self):
        messages = [
            {"role": "user", "content": "Hello"},
        ]
        system, msgs = _openai_to_anthropic_messages(messages)
        assert system == ""
        assert msgs[0]["content"] == [{"type": "text", "text": "Hello"}]

    def test_assistant_with_tool_calls(self):
        messages = [
            {"role": "user", "content": "Read file"},
            {
                "role": "assistant",
                "content": "I'll read that file.",
                "tool_calls": [
                    {
                        "id": "tc_123",
                        "function": {
                            "name": "read",
                            "arguments": '{"path": "/test.md"}',
                        },
                    }
                ],
            },
        ]
        _, msgs = _openai_to_anthropic_messages(messages)
        assert len(msgs) == 2
        assistant = msgs[1]
        assert assistant["role"] == "assistant"
        assert len(assistant["content"]) == 2
        assert assistant["content"][0]["type"] == "text"
        assert assistant["content"][1]["type"] == "tool_use"
        assert assistant["content"][1]["id"] == "tc_123"
        assert assistant["content"][1]["name"] == "read"
        assert assistant["content"][1]["input"] == {"path": "/test.md"}

    def test_tool_result_merged_into_user(self):
        """Tool results must be in user messages (Anthropic format)."""
        messages = [
            {"role": "user", "content": "Do it"},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "tc_1", "function": {"name": "read", "arguments": '{"path": "/a"}'}}
            ]},
            {"role": "tool", "tool_call_id": "tc_1", "content": "file content"},
        ]
        _, msgs = _openai_to_anthropic_messages(messages)
        # tool result should be in a user message
        assert msgs[-1]["role"] == "user"
        assert msgs[-1]["content"][0]["type"] == "tool_result"
        assert msgs[-1]["content"][0]["tool_use_id"] == "tc_1"

    def test_consecutive_user_messages_merged(self):
        """Multiple user messages must be merged (Anthropic requires alternation)."""
        messages = [
            {"role": "user", "content": "First"},
            {"role": "user", "content": "Second"},
        ]
        _, msgs = _openai_to_anthropic_messages(messages)
        assert len(msgs) == 1
        assert len(msgs[0]["content"]) == 2

    def test_multiple_tool_results_merged(self):
        """Multiple tool results should merge into one user message."""
        messages = [
            {"role": "user", "content": "Go"},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "tc_1", "function": {"name": "read", "arguments": '{"path": "/a"}'}},
                {"id": "tc_2", "function": {"name": "read", "arguments": '{"path": "/b"}'}},
            ]},
            {"role": "tool", "tool_call_id": "tc_1", "content": "content a"},
            {"role": "tool", "tool_call_id": "tc_2", "content": "content b"},
        ]
        _, msgs = _openai_to_anthropic_messages(messages)
        # Both tool results should be in one user message
        tool_results_msg = msgs[-1]
        assert tool_results_msg["role"] == "user"
        assert len(tool_results_msg["content"]) == 2
        assert all(b["type"] == "tool_result" for b in tool_results_msg["content"])


class TestResponseConversion:
    """Test Anthropic → OpenAI-like response conversion."""

    def test_text_only_response(self):
        response = SimpleNamespace(
            content=[SimpleNamespace(type="text", text="Hello world")],
        )
        result = _anthropic_response_to_openai(response)
        assert result.content == "Hello world"
        assert result.tool_calls is None

    def test_tool_use_response(self):
        response = SimpleNamespace(
            content=[
                SimpleNamespace(
                    type="tool_use",
                    id="tu_abc",
                    name="read",
                    input={"path": "/test.md"},
                ),
            ],
        )
        result = _anthropic_response_to_openai(response)
        assert result.content is None
        assert len(result.tool_calls) == 1
        tc = result.tool_calls[0]
        assert tc.id == "tu_abc"
        assert tc.function.name == "read"
        assert json.loads(tc.function.arguments) == {"path": "/test.md"}

    def test_mixed_text_and_tool(self):
        response = SimpleNamespace(
            content=[
                SimpleNamespace(type="text", text="Let me read that."),
                SimpleNamespace(type="tool_use", id="tu_1", name="read", input={"path": "/a"}),
            ],
        )
        result = _anthropic_response_to_openai(response)
        assert result.content == "Let me read that."
        assert len(result.tool_calls) == 1

    def test_multiple_tool_calls(self):
        response = SimpleNamespace(
            content=[
                SimpleNamespace(type="tool_use", id="tu_1", name="read", input={"path": "/a"}),
                SimpleNamespace(type="tool_use", id="tu_2", name="list", input={"path": "/"}),
            ],
        )
        result = _anthropic_response_to_openai(response)
        assert len(result.tool_calls) == 2
        assert result.tool_calls[0].function.name == "read"
        assert result.tool_calls[1].function.name == "list"
