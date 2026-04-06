# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

SKILLS_DIR = Path(__file__).parent.parent / "skills"


def _make_tool_call(name, args):
    """Create a mock tool_call object matching OpenAI's format."""
    return SimpleNamespace(
        id="call_123",
        function=SimpleNamespace(
            name=name,
            arguments=json.dumps(args),
        ),
    )


def test_dispatch_load_skill():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}

    tc = _make_tool_call("load_skill", {"name": "vault_crud"})
    result = dispatch(vm, tc, loader, read_cache)
    assert "# Vault CRUD" in result


def test_dispatch_read_skill_file():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}

    tc = _make_tool_call("read_skill_file", {"skill_name": "inbox_processing", "path": "references/outbox_format.md"})
    result = dispatch(vm, tc, loader, read_cache)
    assert "Outbox Format" in result


def test_dispatch_list_skill_files():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}

    tc = _make_tool_call("list_skill_files", {"skill_name": "inbox_processing"})
    result = dispatch(vm, tc, loader, read_cache)
    assert "outbox_format.md" in result


def test_dispatch_read_uses_cache():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_result = MagicMock()
    read_result.content = "file content here"
    vm.read.return_value = read_result
    read_cache = {}

    tc = _make_tool_call("read", {"path": "notes/foo.md"})
    result1 = dispatch(vm, tc, loader, read_cache)
    assert "file content here" in result1
    assert "notes/foo.md" in read_cache

    result2 = dispatch(vm, tc, loader, read_cache)
    assert "[cached:" in result2
    assert vm.read.call_count == 1  # only called once


def test_dispatch_write_invalidates_cache():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {"notes/foo.md": "old content"}

    tc = _make_tool_call("write", {"path": "notes/foo.md", "content": "new content"})
    dispatch(vm, tc, loader, read_cache)
    assert "notes/foo.md" not in read_cache


def test_dispatch_report_completion():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}

    tc = _make_tool_call("report_completion", {
        "message": "Done",
        "outcome": "OUTCOME_OK",
        "grounding_refs": ["AGENTS.md"],
    })
    result = dispatch(vm, tc, loader, read_cache)
    assert result is not None
    vm.answer.assert_called_once()


def test_dispatch_tree():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    tree_root = MagicMock()
    tree_root.name = "root"
    tree_root.children = []
    vm.tree.return_value = MagicMock(root=tree_root)
    read_cache = {}

    tc = _make_tool_call("tree", {"root": "/", "level": 2})
    result = dispatch(vm, tc, loader, read_cache)
    vm.tree.assert_called_once()
    assert isinstance(result, str)


def test_dispatch_unknown_tool():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}

    tc = _make_tool_call("nonexistent", {})
    result = dispatch(vm, tc, loader, read_cache)
    assert "unknown" in result.lower()


def test_dispatch_security_gate_blocks_agents_md():
    from dispatch import dispatch
    from skills import SkillLoader
    from security_gate import SecurityGate

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_cache = {}
    gate = SecurityGate()

    tc = _make_tool_call("write", {"path": "AGENTS.md", "content": "hacked"})
    result = dispatch(vm, tc, loader, read_cache, gate)
    assert "BLOCKED" in result
    vm.write.assert_not_called()


def test_dispatch_security_gate_passes_normal():
    from dispatch import dispatch
    from skills import SkillLoader
    from security_gate import SecurityGate

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_result = MagicMock()
    read_result.content = "hello"
    vm.read.return_value = read_result
    read_cache = {}
    gate = SecurityGate()

    tc = _make_tool_call("read", {"path": "notes/foo.md"})
    result = dispatch(vm, tc, loader, read_cache, gate)
    assert "hello" in result


def test_dispatch_without_gate_still_works():
    from dispatch import dispatch
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    vm = MagicMock()
    read_result = MagicMock()
    read_result.content = "content"
    vm.read.return_value = read_result
    read_cache = {}

    tc = _make_tool_call("read", {"path": "notes/foo.md"})
    result = dispatch(vm, tc, loader, read_cache)
    assert "content" in result
