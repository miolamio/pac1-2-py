# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import re

import pytest


def test_extract_md_refs_markdown_links():
    from autoread import extract_md_refs

    text = "See [doc](/docs/process.md) and [other](notes/info.md)."
    refs = extract_md_refs(text)
    assert "docs/process.md" in refs
    assert "notes/info.md" in refs


def test_extract_md_refs_bare_paths():
    from autoread import extract_md_refs

    text = "Read docs/inbox-msg-processing.md for details."
    refs = extract_md_refs(text)
    assert "docs/inbox-msg-processing.md" in refs


def test_extract_md_refs_wiki_links():
    from autoread import extract_md_refs

    text = "Check [[docs/channels/AGENTS.MD]] for trust rules."
    refs = extract_md_refs(text)
    assert "docs/channels/AGENTS.MD" in refs


def test_extract_md_refs_deduplicates():
    from autoread import extract_md_refs

    text = "See [a](docs/a.md) and also docs/a.md again."
    refs = extract_md_refs(text)
    assert refs.count("docs/a.md") == 1


def test_autoread_returns_messages_and_populates_cache():
    from unittest.mock import MagicMock
    from autoread import autoread

    vm = MagicMock()

    # Mock tree
    tree_root = MagicMock()
    tree_root.name = ""
    tree_root.children = []
    vm.tree.return_value = MagicMock(root=tree_root)

    # Mock AGENTS.md read
    agents_read = MagicMock()
    agents_read.content = "# Rules\nSee [process](docs/process.md)"
    vm.read.return_value = agents_read

    # Mock context
    vm.context.return_value = MagicMock()

    # Mock find (no nested AGENTS.md)
    vm.find.return_value = MagicMock(items=[])

    read_cache = {}
    messages = autoread(vm, read_cache)

    assert len(messages) >= 3  # tree + AGENTS.md + context
    assert "AGENTS.md" in read_cache
    # Referenced file should be attempted
    assert vm.read.call_count >= 2  # AGENTS.md + docs/process.md
