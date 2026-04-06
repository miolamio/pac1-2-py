# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

def prune_context(messages, autoread_end_idx, keep_recent=8):
    """Compress old conversation messages, keep system/autoread/task/recent intact.

    Preserves assistant+tool message groups — never splits a tool call from its results.
    """
    preamble = messages[:autoread_end_idx]      # system + autoread
    task = messages[autoread_end_idx]            # task instruction
    conversation = messages[autoread_end_idx + 1:]  # assistant/tool/user messages

    # Find group boundaries: each group starts with an assistant message
    group_starts = []
    for i, msg in enumerate(conversation):
        if msg.get("role") == "assistant":
            group_starts.append(i)

    if len(group_starts) <= keep_recent:
        return messages  # not enough groups to prune

    # Keep last `keep_recent` groups
    cut_idx = group_starts[-keep_recent]
    old = conversation[:cut_idx]
    recent = conversation[cut_idx:]

    summary_lines = []
    for msg in old:
        if msg.get("role") == "assistant" and msg.get("tool_calls"):
            for tc in msg["tool_calls"]:
                summary_lines.append(f"- Called {tc['function']['name']}")
        elif msg.get("role") == "tool":
            content = msg.get("content", "")
            if len(content) > 80:
                content = content[:80] + "..."
            summary_lines.append(f"  -> {content}")

    summary = {
        "role": "user",
        "content": f"[Steps 1-{len(group_starts) - keep_recent} summary]\n" + "\n".join(summary_lines),
    }

    return preamble + [task, summary] + recent


def check_circuit_breaker(result_text, error_streak, messages):
    """Track consecutive identical errors. Inject nudge after 3."""
    is_error = (
        result_text.startswith("ERR")
        or result_text.startswith("Error")
        or "Error:" in result_text[:60]
    )

    if is_error:
        error_streak.append(result_text[:100])
        if len(error_streak) >= 3 and len(set(error_streak[-3:])) == 1:
            messages.append({
                "role": "user",
                "content": (
                    "SYSTEM: You have failed 3 times with the same error. "
                    "Either try a fundamentally different approach or "
                    "report_completion with the appropriate outcome."
                ),
            })
            error_streak.clear()
    else:
        error_streak.clear()
