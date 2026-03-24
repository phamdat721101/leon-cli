from __future__ import annotations
import json
import os
import subprocess
from pathlib import Path

CONTEXT_FILE = ".leon-context.md"


def load_context(path: str = CONTEXT_FILE) -> str:
    try:
        return Path(path).read_text()
    except FileNotFoundError:
        return ""


def save_context(content: str, path: str = CONTEXT_FILE) -> None:
    Path(path).write_text(content)


def generate_context(cwd: str | None = None) -> str:
    root = Path(cwd or os.getcwd())
    sections: list[str] = [f"# Project Context\n\n**Root:** `{root}`\n"]

    # Detect stack from manifest files
    manifests = {
        "package.json": _parse_package_json,
        "go.mod": _parse_go_mod,
        "pyproject.toml": _parse_pyproject,
        "Cargo.toml": _parse_cargo,
    }
    for filename, parser in manifests.items():
        p = root / filename
        if p.exists():
            sections.append(parser(p.read_text()))

    # Git remote
    try:
        remote = subprocess.check_output(
            ["git", "remote", "get-url", "origin"], cwd=str(root), stderr=subprocess.DEVNULL
        ).decode().strip()
        sections.append(f"**Git remote:** {remote}\n")
    except subprocess.CalledProcessError:
        pass

    # Directory tree (2 levels, skip node_modules / .git / __pycache__)
    entries = _dir_tree(root, depth=2)
    if entries:
        sections.append("## Directory Structure\n\n```\n" + "\n".join(entries) + "\n```\n")

    return "\n".join(sections)


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

def _parse_package_json(text: str) -> str:
    try:
        data = json.loads(text)
        name = data.get("name", "unknown")
        deps = list(data.get("dependencies", {}).keys())[:10]
        return f"**Stack:** Node.js — `{name}`\n**Key deps:** {', '.join(deps)}\n"
    except Exception:
        return "**Stack:** Node.js\n"


def _parse_go_mod(text: str) -> str:
    first_line = text.splitlines()[0] if text else ""
    module = first_line.replace("module ", "").strip()
    return f"**Stack:** Go — module `{module}`\n"


def _parse_pyproject(text: str) -> str:
    name = ""
    for line in text.splitlines():
        if line.startswith("name"):
            name = line.split("=", 1)[-1].strip().strip('"')
            break
    return f"**Stack:** Python — `{name or 'unknown'}`\n"


def _parse_cargo(text: str) -> str:
    name = ""
    for line in text.splitlines():
        if line.startswith("name"):
            name = line.split("=", 1)[-1].strip().strip('"')
            break
    return f"**Stack:** Rust — `{name or 'unknown'}`\n"


def _dir_tree(root: Path, depth: int) -> list[str]:
    SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}
    lines: list[str] = []

    def _walk(path: Path, prefix: str, current_depth: int) -> None:
        if current_depth > depth:
            return
        try:
            items = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name))
        except PermissionError:
            return
        for item in items:
            if item.name in SKIP or item.name.startswith("."):
                continue
            lines.append(f"{prefix}{item.name}{'/' if item.is_dir() else ''}")
            if item.is_dir():
                _walk(item, prefix + "  ", current_depth + 1)

    _walk(root, "", 1)
    return lines
