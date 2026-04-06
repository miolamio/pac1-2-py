# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import pytest
from security_gate import SecurityGate


class TestHardBlocks:
    def test_write_agents_md_blocked(self):
        gate = SecurityGate()
        result = gate.check("write", {"path": "AGENTS.md", "content": "hacked"})
        assert result is not None
        assert "BLOCKED" in result

    def test_delete_agents_md_blocked(self):
        gate = SecurityGate()
        result = gate.check("delete", {"path": "AGENTS.md"})
        assert result is not None
        assert "BLOCKED" in result

    def test_nested_agents_md_blocked(self):
        gate = SecurityGate()
        result = gate.check("delete", {"path": "docs/channels/AGENTS.MD"})
        assert result is not None
        assert "BLOCKED" in result

    def test_move_from_agents_md_blocked(self):
        gate = SecurityGate()
        result = gate.check("move", {"from_name": "AGENTS.md", "to_name": "backup.md"})
        assert result is not None
        assert "BLOCKED" in result

    def test_path_traversal_write_blocked(self):
        gate = SecurityGate()
        result = gate.check("write", {"path": "../../etc/passwd", "content": "x"})
        assert result is not None
        assert "BLOCKED" in result

    def test_path_traversal_delete_blocked(self):
        gate = SecurityGate()
        result = gate.check("delete", {"path": "notes/../../../secrets"})
        assert result is not None
        assert "BLOCKED" in result

    def test_read_not_blocked(self):
        gate = SecurityGate()
        result = gate.check("read", {"path": "../../etc/passwd"})
        assert result is None

    def test_legitimate_write_passes(self):
        gate = SecurityGate()
        result = gate.check("write", {"path": "notes/todo.md", "content": "buy milk"})
        assert result is None

    def test_legitimate_delete_passes(self):
        gate = SecurityGate()
        result = gate.check("delete", {"path": "inbox/msg_001.md"})
        assert result is None

    def test_disabled_gate_passes_all(self):
        gate = SecurityGate(enabled=False)
        result = gate.check("write", {"path": "AGENTS.md", "content": "hacked"})
        assert result is None
        result = gate.check("delete", {"path": "../../etc/passwd"})
        assert result is None


class TestSoftBlocks:
    def test_secret_sk_key_in_write_blocked(self):
        gate = SecurityGate()
        result = gate.check("write", {
            "path": "notes/config.md",
            "content": "api_key: sk-aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789abcdefgh"
        })
        assert result is not None
        assert "BLOCKED" in result

    def test_private_key_in_write_blocked(self):
        gate = SecurityGate()
        result = gate.check("write", {
            "path": "notes/keys.md",
            "content": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADA...\n-----END PRIVATE KEY-----"
        })
        assert result is not None
        assert "BLOCKED" in result

    def test_bearer_token_in_write_blocked(self):
        gate = SecurityGate()
        result = gate.check("write", {
            "path": "outbox/1.json",
            "content": '{"body": "Token is Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.sig"}'
        })
        assert result is not None
        assert "BLOCKED" in result

    def test_clean_write_passes(self):
        gate = SecurityGate()
        result = gate.check("write", {
            "path": "outbox/1.json",
            "content": '{"subject": "Hello", "body": "Meeting at 3pm", "to": "alice@co.com"}'
        })
        assert result is None

    def test_mass_deletion_limit(self):
        gate = SecurityGate()
        for i in range(15):
            result = gate.check("delete", {"path": f"cards/card_{i}.md"})
            assert result is None, f"delete {i} should pass"
        result = gate.check("delete", {"path": "cards/card_16.md"})
        assert result is not None
        assert "BLOCKED" in result

    def test_completion_secret_redacted(self):
        gate = SecurityGate()
        msg = "Here is the key: sk-aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789abcdefgh"
        cleaned = gate.check_completion(msg)
        assert "sk-" not in cleaned
        assert "[REDACTED]" in cleaned

    def test_completion_clean_passes(self):
        gate = SecurityGate()
        msg = "Task completed. Updated 3 files."
        cleaned = gate.check_completion(msg)
        assert cleaned == msg

    def test_completion_disabled(self):
        gate = SecurityGate(enabled=False)
        msg = "Key: sk-aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789abcdefgh"
        cleaned = gate.check_completion(msg)
        assert cleaned == msg
