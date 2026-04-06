# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import os
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).parent.parent / "skills"


def test_skill_loader_discovers_skills():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    assert "vault_crud" in loader.skills
    assert "inbox_processing" in loader.skills


def test_skill_loader_parses_description():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    assert loader.skills["vault_crud"]["description"] == "Create, read, update, delete vault files"
    assert loader.skills["inbox_processing"]["description"] == "Process inbox emails, write to outbox with seq.json"


def test_get_catalog_lists_all_skills():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    catalog = loader.get_catalog()
    assert "vault_crud:" in catalog
    assert "inbox_processing:" in catalog


def test_load_skill_returns_body_without_frontmatter():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    body = loader.load_skill("vault_crud")
    assert "# Vault CRUD" in body
    assert "---" not in body
    assert "name:" not in body


def test_load_skill_caches_on_second_call():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    first = loader.load_skill("vault_crud")
    second = loader.load_skill("vault_crud")
    assert first != second
    assert "[already loaded" in second


def test_load_skill_unknown_name():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    result = loader.load_skill("nonexistent")
    assert "not found" in result.lower()


def test_read_skill_file_returns_content():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    content = loader.read_skill_file("inbox_processing", "references/outbox_format.md")
    assert "Outbox Format" in content


def test_read_skill_file_caches():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    first = loader.read_skill_file("inbox_processing", "references/outbox_format.md")
    second = loader.read_skill_file("inbox_processing", "references/outbox_format.md")
    assert "[already loaded" in second


def test_read_skill_file_blocks_traversal():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    result = loader.read_skill_file("inbox_processing", "../../pyproject.toml")
    assert "denied" in result.lower()


def test_list_skill_files_shows_references():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    files = loader.list_skill_files("inbox_processing")
    assert "references/outbox_format.md" in files


def test_list_skill_files_empty_for_no_extras():
    from skills import SkillLoader

    loader = SkillLoader(SKILLS_DIR)
    files = loader.list_skill_files("vault_crud")
    assert "no additional files" in files.lower()
