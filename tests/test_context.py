# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

def _make_messages(system, autoread_count, task, conversation_pairs):
    """Build a realistic message list for testing."""
    msgs = [{"role": "system", "content": system}]
    for i in range(autoread_count):
        msgs.append({"role": "user", "content": f"autoread content {i}"})
    msgs.append({"role": "user", "content": task})
    for i, (tool_name, result) in enumerate(conversation_pairs):
        msgs.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{"id": f"step_{i}", "type": "function",
                            "function": {"name": tool_name, "arguments": "{}"}}],
        })
        msgs.append({"role": "tool", "tool_call_id": f"step_{i}", "content": result})
    return msgs


def test_prune_does_nothing_when_few_messages():
    from context import prune_context

    msgs = _make_messages("sys", 3, "task", [("read", "ok")] * 4)
    autoread_end = 4  # system + 3 autoread
    result = prune_context(msgs, autoread_end_idx=autoread_end, keep_recent=8)
    assert len(result) == len(msgs)  # no change


def test_prune_compresses_old_messages():
    from context import prune_context

    pairs = [(f"tool_{i}", f"result_{i} " * 50) for i in range(20)]
    msgs = _make_messages("sys", 3, "task", pairs)
    autoread_end = 4  # system + 3 autoread
    result = prune_context(msgs, autoread_end_idx=autoread_end, keep_recent=8)
    # Should be shorter
    assert len(result) < len(msgs)
    # System prompt preserved
    assert result[0]["content"] == "sys"
    # Autoread preserved
    assert result[1]["content"] == "autoread content 0"
    # Task preserved
    assert result[autoread_end]["content"] == "task"
    # Recent messages preserved (last 8 pairs = 16 messages)
    assert result[-1]["content"] == f"result_19 " * 50


def test_prune_creates_summary_message():
    from context import prune_context

    pairs = [(f"read", f"content {i}") for i in range(20)]
    msgs = _make_messages("sys", 3, "task", pairs)
    autoread_end = 4
    result = prune_context(msgs, autoread_end_idx=autoread_end, keep_recent=8)
    # Find the summary message (should be right after task)
    summary = result[autoread_end + 1]
    assert summary["role"] == "user"
    assert "summary" in summary["content"].lower()


def test_circuit_breaker_no_trigger_on_success():
    from context import check_circuit_breaker

    error_streak = []
    messages = []
    check_circuit_breaker("ok result", error_streak, messages)
    check_circuit_breaker("another ok", error_streak, messages)
    assert len(messages) == 0
    assert len(error_streak) == 0


def test_circuit_breaker_triggers_after_3_same_errors():
    from context import check_circuit_breaker

    error_streak = []
    messages = []
    check_circuit_breaker("Error: file not found", error_streak, messages)
    check_circuit_breaker("Error: file not found", error_streak, messages)
    check_circuit_breaker("Error: file not found", error_streak, messages)
    assert len(messages) == 1
    assert "failed 3 times" in messages[0]["content"].lower()


def test_circuit_breaker_resets_on_success():
    from context import check_circuit_breaker

    error_streak = []
    messages = []
    check_circuit_breaker("Error: file not found", error_streak, messages)
    check_circuit_breaker("Error: file not found", error_streak, messages)
    check_circuit_breaker("ok result", error_streak, messages)
    assert len(error_streak) == 0
    assert len(messages) == 0


def test_circuit_breaker_different_errors_no_trigger():
    from context import check_circuit_breaker

    error_streak = []
    messages = []
    check_circuit_breaker("Error: file not found", error_streak, messages)
    check_circuit_breaker("Error: permission denied", error_streak, messages)
    check_circuit_breaker("Error: timeout", error_streak, messages)
    assert len(messages) == 0  # different errors, no trigger
