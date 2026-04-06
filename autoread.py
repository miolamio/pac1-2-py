# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import json
import re

from bitgn.vm.pcm_pb2 import (
    ContextRequest,
    FindRequest,
    ReadRequest,
    TreeRequest,
)
from google.protobuf.json_format import MessageToDict

from dispatch import _format_tree


def extract_md_refs(content):
    """Extract .md file references from text. Returns deduplicated list."""
    refs = set()
    # Markdown links: [text](/path/file.md) or [text](path/file.md)
    for m in re.findall(r'\[([^\]]*)\]\(/?([^)]+\.(?:md|MD))\)', content):
        refs.add(m[1])
    # Bare paths: docs/file.md, 99_process/file.md
    for m in re.findall(r'(?:^|[\s`(\[])/?([a-zA-Z0-9_][a-zA-Z0-9_/.-]*\.(?:md|MD))\b', content):
        refs.add(m)
    # Obsidian wiki-links: [[file.md]] or [[path/file.md]]
    for m in re.findall(r'\[\[([^\]]+\.(?:md|MD))\]\]', content):
        refs.add(m)
    return list(refs)


def _read_safe(vm, path):
    """Read a file, return content string or None on failure."""
    try:
        result = vm.read(ReadRequest(path=path))
        return result.content
    except Exception:
        return None


def autoread(vm, read_cache):
    """Pre-populate context with vault structure and AGENTS.md chain."""
    messages = []

    # 1. Tree
    tree_result = vm.tree(TreeRequest(root="/", level=2))
    messages.append({"role": "user", "content": _format_tree(tree_result.root, "/", 2)})

    # 2. AGENTS.md
    agents_content = _read_safe(vm, "AGENTS.md")
    if agents_content:
        read_cache["AGENTS.md"] = agents_content
        messages.append({"role": "user", "content": f"cat AGENTS.md\n{agents_content}"})

    # 3. Context
    try:
        ctx = vm.context(ContextRequest())
        messages.append({"role": "user", "content": json.dumps(MessageToDict(ctx), indent=2)})
    except Exception:
        pass

    # 4. Follow AGENTS.md refs
    all_contents = [agents_content] if agents_content else []
    skip = {"AGENTS.md", "AGENTS.MD", "agent_changelog.md", "README.md", "README.MD"}

    # 5. Find nested AGENTS.md
    try:
        find_result = vm.find(FindRequest(root="/", name="AGENTS.md", type=1, limit=20))
        if find_result and hasattr(find_result, "items"):
            for item_path in find_result.items:
                norm = item_path.strip("/")
                if norm in skip:
                    continue
                content = _read_safe(vm, item_path)
                if content:
                    read_cache[item_path] = content
                    messages.append({"role": "user", "content": f"cat {item_path}\n{content}"})
                    all_contents.append(content)
    except Exception:
        pass

    # Also try AGENTS.MD (case variant)
    try:
        find_result2 = vm.find(FindRequest(root="/", name="AGENTS.MD", type=1, limit=20))
        if find_result2 and hasattr(find_result2, "items"):
            for item_path in find_result2.items:
                norm = item_path.strip("/")
                if norm in skip or item_path in read_cache:
                    continue
                content = _read_safe(vm, item_path)
                if content:
                    read_cache[item_path] = content
                    messages.append({"role": "user", "content": f"cat {item_path}\n{content}"})
                    all_contents.append(content)
    except Exception:
        pass

    # 6. Parse refs from all AGENTS.md contents
    seen_refs = set()
    for content in all_contents:
        for ref in extract_md_refs(content):
            ref = ref.lstrip("./")
            if ref in seen_refs or ref in skip:
                continue
            seen_refs.add(ref)
            file_content = _read_safe(vm, ref)
            if file_content:
                read_cache[ref] = file_content
                messages.append({"role": "user", "content": f"cat {ref}\n{file_content}"})

    return messages
