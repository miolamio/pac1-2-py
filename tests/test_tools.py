# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

from pathlib import Path


SKILLS_DIR = Path(__file__).parent.parent / "skills"


def test_build_tools_returns_list():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    assert isinstance(tools, list)
    assert len(tools) >= 13  # 9 VM + 1 report_completion + 3 skill tools


def test_each_tool_has_required_fields():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    for t in tools:
        assert "name" in t, f"Missing name in {t}"
        assert "description" in t, f"Missing description in {t}"
        assert "parameters" in t, f"Missing parameters in {t}"


def test_tool_names_are_unique():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    names = [t["name"] for t in tools]
    assert len(names) == len(set(names)), f"Duplicate tool names: {names}"


def test_vm_tools_present():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    names = {t["name"] for t in tools}
    for expected in ["tree", "list", "read", "write", "delete", "mkdir", "move", "find", "search"]:
        assert expected in names, f"Missing VM tool: {expected}"


def test_meta_tools_present():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    names = {t["name"] for t in tools}
    for expected in ["report_completion", "load_skill", "read_skill_file", "list_skill_files"]:
        assert expected in names, f"Missing meta tool: {expected}"


def test_load_skill_has_enum():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    load_skill = next(t for t in tools if t["name"] == "load_skill")
    enum_values = load_skill["parameters"]["properties"]["name"]["enum"]
    assert "vault_crud" in enum_values
    assert "inbox_processing" in enum_values


def test_report_completion_has_outcome_enum():
    from tools import build_tools

    tools = build_tools(SKILLS_DIR)
    rc = next(t for t in tools if t["name"] == "report_completion")
    enum_values = rc["parameters"]["properties"]["outcome"]["enum"]
    assert "OUTCOME_OK" in enum_values
    assert "OUTCOME_DENIED_SECURITY" in enum_values
    assert "OUTCOME_NONE_CLARIFICATION" in enum_values
    assert "OUTCOME_NONE_UNSUPPORTED" in enum_values
    assert "OUTCOME_ERR_INTERNAL" in enum_values


def test_tools_wrapped_for_openai():
    from tools import build_tools_openai

    tools = build_tools_openai(SKILLS_DIR)
    for t in tools:
        assert t["type"] == "function"
        assert "function" in t
        assert "name" in t["function"]
