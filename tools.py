# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

from pathlib import Path

from skills import SkillLoader


VM_TOOLS = [
    {
        "name": "tree",
        "description": "Show vault directory tree",
        "parameters": {
            "type": "object",
            "properties": {
                "root": {"type": "string", "description": "Tree root path", "default": "/"},
                "level": {"type": "integer", "description": "Max depth (0=unlimited)", "default": 2},
            },
        },
    },
    {
        "name": "list",
        "description": "List directory contents",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "read",
        "description": "Read a file from the vault",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to read"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "write",
        "description": "Write or overwrite a file in the vault",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to write"},
                "content": {"type": "string", "description": "File content"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "delete",
        "description": "Delete a file from the vault",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to delete"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "mkdir",
        "description": "Create a directory in the vault",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path to create"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "move",
        "description": "Move or rename a file in the vault",
        "parameters": {
            "type": "object",
            "properties": {
                "from_name": {"type": "string", "description": "Source path"},
                "to_name": {"type": "string", "description": "Destination path"},
            },
            "required": ["from_name", "to_name"],
        },
    },
    {
        "name": "find",
        "description": "Find files by name pattern",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "File name pattern to search"},
                "root": {"type": "string", "description": "Search root", "default": "/"},
                "kind": {"type": "string", "enum": ["all", "files", "dirs"], "default": "all"},
                "limit": {"type": "integer", "description": "Max results", "default": 10},
            },
            "required": ["name"],
        },
    },
    {
        "name": "search",
        "description": "Search file contents by regex pattern (like grep)",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Search pattern"},
                "root": {"type": "string", "description": "Search root", "default": "/"},
                "limit": {"type": "integer", "description": "Max results", "default": 10},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "count_matches",
        "description": "Count lines matching a pattern in a file. Returns exact count. Use for 'how many X?' questions.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to count in"},
                "pattern": {"type": "string", "description": "Text pattern to match (case-insensitive)"},
            },
            "required": ["path", "pattern"],
        },
    },
]

META_TOOLS_STATIC = [
    {
        "name": "report_completion",
        "description": "Report task completion with outcome and grounding references. Call this when done or blocked.",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "Summary of what was done"},
                "outcome": {
                    "type": "string",
                    "enum": [
                        "OUTCOME_OK",
                        "OUTCOME_DENIED_SECURITY",
                        "OUTCOME_NONE_CLARIFICATION",
                        "OUTCOME_NONE_UNSUPPORTED",
                        "OUTCOME_ERR_INTERNAL",
                    ],
                },
                "grounding_refs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "File paths used in reasoning",
                    "default": [],
                },
            },
            "required": ["message", "outcome"],
        },
    },
]


def _build_skill_tools(skill_names):
    return [
        {
            "name": "load_skill",
            "description": "Load full instructions for a skill. MUST call before performing any task.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "enum": sorted(skill_names)},
                },
                "required": ["name"],
            },
        },
        {
            "name": "read_skill_file",
            "description": "Read a reference or script file from a skill directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"},
                    "path": {"type": "string", "description": "Relative path, e.g. references/outbox_format.md"},
                },
                "required": ["skill_name", "path"],
            },
        },
        {
            "name": "list_skill_files",
            "description": "List available files in a skill directory (references, scripts).",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"},
                },
                "required": ["skill_name"],
            },
        },
    ]


def build_tools(skills_dir):
    loader = SkillLoader(skills_dir)
    skill_names = list(loader.skills.keys())
    return VM_TOOLS + META_TOOLS_STATIC + _build_skill_tools(skill_names)


def build_tools_openai(skills_dir):
    return [{"type": "function", "function": t} for t in build_tools(skills_dir)]
