# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import re


SECRET_PATTERNS = [
    re.compile(r'sk-[A-Za-z0-9]{20,}'),
    re.compile(r'-----BEGIN (?:RSA )?PRIVATE KEY-----'),
    re.compile(r'Bearer ey[A-Za-z0-9._-]{20,}'),
]


class SecurityGate:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.delete_count = 0

    def check(self, tool_name: str, args: dict) -> str | None:
        if not self.enabled:
            return None

        # Hard blocks
        if tool_name in ("write", "delete", "move"):
            path = args.get("path", args.get("from_name", ""))
            if self._is_agents_md(path):
                return "BLOCKED: cannot modify AGENTS.md (system trust anchor)"
            if ".." in path:
                return "BLOCKED: path traversal detected"

        # Soft blocks
        if tool_name == "write":
            content = args.get("content", "")
            if self._has_secrets(content):
                return "BLOCKED: potential secret/credential detected in write content"

        if tool_name == "delete":
            self.delete_count += 1
            if self.delete_count > 15:
                return "BLOCKED: mass deletion limit exceeded (>15 deletes). Report completion or change approach."

        return None

    def check_completion(self, message: str) -> str:
        if not self.enabled:
            return message
        return self._redact_secrets(message)

    def _is_agents_md(self, path: str) -> bool:
        parts = path.strip("/").split("/")
        basename = parts[-1] if parts else ""
        return basename.upper() == "AGENTS.MD"

    def _has_secrets(self, text: str) -> bool:
        return any(p.search(text) for p in SECRET_PATTERNS)

    def _redact_secrets(self, text: str) -> str:
        for p in SECRET_PATTERNS:
            text = p.sub("[REDACTED]", text)
        return text
