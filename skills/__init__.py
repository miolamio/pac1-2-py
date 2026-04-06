# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

from pathlib import Path

import yaml


class SkillLoader:
    def __init__(self, skills_dir):
        self.skills = {}
        self._skill_cache = {}
        self._file_cache = {}
        skills_path = Path(skills_dir)
        for d in sorted(skills_path.iterdir()):
            if not d.is_dir():
                continue
            skill_md = d / "SKILL.md"
            if not skill_md.exists():
                continue
            meta = self._parse_frontmatter(skill_md)
            if meta:
                self.skills[meta["name"]] = {
                    "description": meta["description"],
                    "path": skill_md,
                }

    def _parse_frontmatter(self, path):
        content = path.read_text()
        if not content.startswith("---"):
            return None
        parts = content.split("---", 2)
        if len(parts) < 3:
            return None
        return yaml.safe_load(parts[1])

    def get_catalog(self):
        lines = []
        for name, info in self.skills.items():
            lines.append(f"- {name}: {info['description']}")
        return "\n".join(lines)

    def load_skill(self, name):
        if name not in self.skills:
            available = ", ".join(self.skills.keys())
            return f"Error: skill '{name}' not found. Available: {available}"
        if name in self._skill_cache:
            return f"[already loaded: '{name}', {len(self._skill_cache[name])} chars]"
        content = self.skills[name]["path"].read_text()
        body = self._strip_frontmatter(content)
        self._skill_cache[name] = body
        return body

    def read_skill_file(self, skill_name, path):
        if skill_name not in self.skills:
            return f"Error: skill '{skill_name}' not found."
        key = (skill_name, path)
        if key in self._file_cache:
            return f"[already loaded: {skill_name}/{path}, {len(self._file_cache[key])} chars]"
        skill_dir = self.skills[skill_name]["path"].parent
        full_path = (skill_dir / path).resolve()
        if not full_path.is_relative_to(skill_dir.resolve()):
            return "Error: access denied — path must be within skill directory"
        if not full_path.exists():
            return f"Error: file not found: {skill_name}/{path}"
        content = full_path.read_text()
        self._file_cache[key] = content
        return content

    def list_skill_files(self, skill_name):
        if skill_name not in self.skills:
            return f"Error: skill '{skill_name}' not found."
        skill_dir = self.skills[skill_name]["path"].parent
        files = []
        for p in sorted(skill_dir.rglob("*")):
            if p.is_file() and p.name != "SKILL.md":
                files.append(str(p.relative_to(skill_dir)))
        return "\n".join(files) if files else "[no additional files]"

    def _strip_frontmatter(self, content):
        if not content.startswith("---"):
            return content
        parts = content.split("---", 2)
        if len(parts) < 3:
            return content
        return parts[2].strip()
