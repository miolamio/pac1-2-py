# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

SKILLS_DIR = Path(__file__).parent.parent / "skills"


def test_build_system_prompt_contains_catalog():
    from agent import build_system_prompt
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    prompt = build_system_prompt(loader)
    assert "vault_crud" in prompt
    assert "inbox_processing" in prompt
    assert "load_skill" in prompt
    assert len(prompt) < 3000  # should be compact (grew with security rules)


def test_build_system_prompt_has_workflow():
    from agent import build_system_prompt
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    prompt = build_system_prompt(loader)
    assert "WORKFLOW" in prompt
    assert "AGENTS.md" in prompt


def test_should_prune_returns_correct_schedule():
    from agent import should_prune

    assert should_prune(14) is False
    assert should_prune(15) is True
    assert should_prune(16) is False
    assert should_prune(25) is True
    assert should_prune(35) is True


def test_run_agent_completes_on_report(monkeypatch):
    """Integration test: mock VM and LLM, verify agent completes."""
    from agent import run_agent

    # Mock VM
    mock_vm_class = MagicMock()
    mock_vm = MagicMock()
    mock_vm_class.return_value = mock_vm

    # Tree
    tree_root = MagicMock()
    tree_root.name = ""
    tree_root.children = []
    mock_vm.tree.return_value = MagicMock(root=tree_root)

    # Read AGENTS.md
    agents_read = MagicMock()
    agents_read.content = "# Rules\nNo special rules."
    mock_vm.read.return_value = agents_read

    # Context
    mock_vm.context.return_value = MagicMock()

    # Find (no nested AGENTS.md)
    mock_vm.find.return_value = MagicMock(items=[])

    # Answer
    mock_vm.answer.return_value = MagicMock()

    # Mock LLM response: load_skill then report_completion
    call_count = [0]

    def fake_call_llm(messages, tools, model):
        call_count[0] += 1
        if call_count[0] == 1:
            # First call: load_skill
            msg = SimpleNamespace(
                content=None,
                tool_calls=[SimpleNamespace(
                    id="call_1",
                    function=SimpleNamespace(
                        name="load_skill",
                        arguments=json.dumps({"name": "vault_crud"}),
                    ),
                )],
            )
            return msg
        else:
            # Second call: report_completion
            msg = SimpleNamespace(
                content=None,
                tool_calls=[SimpleNamespace(
                    id="call_2",
                    function=SimpleNamespace(
                        name="report_completion",
                        arguments=json.dumps({
                            "message": "Done",
                            "outcome": "OUTCOME_OK",
                            "grounding_refs": [],
                        }),
                    ),
                )],
            )
            return msg

    monkeypatch.setattr("agent.PcmRuntimeClientSync", mock_vm_class)
    monkeypatch.setattr("agent.call_llm", fake_call_llm)

    run_agent("test-model", "http://fake:1234", "Do something")
    mock_vm.answer.assert_called_once()
