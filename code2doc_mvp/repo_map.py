from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .models import FileRecord, ImportRecord, RouteRecord, SymbolRecord

ENTRY_NAMES = {"main.py", "app.py", "server.py", "asgi.py", "wsgi.py", "manage.py"}


def detect_tech_stack(files: list[FileRecord], imports: list[ImportRecord]) -> list[str]:
    stack: set[str] = set()
    languages = Counter(item.language for item in files if item.language != "Other")
    for language, _ in languages.most_common(5):
        stack.add(language)

    file_names = {Path(item.path).name.lower() for item in files}
    imported_names = {item.imported.split(".")[0] for item in imports}
    if "fastapi" in imported_names:
        stack.add("FastAPI")
    if "flask" in imported_names:
        stack.add("Flask")
    if "django" in imported_names or "manage.py" in file_names:
        stack.add("Django")
    if "pydantic" in imported_names:
        stack.add("Pydantic")
    if "sqlalchemy" in imported_names:
        stack.add("SQLAlchemy")
    if "pytest" in imported_names or any(item.path.startswith("tests/") for item in files):
        stack.add("pytest")
    if "requirements.txt" in file_names:
        stack.add("pip requirements")
    if "pyproject.toml" in file_names:
        stack.add("pyproject")
    return sorted(stack)


def detect_entry_candidates(files: list[FileRecord], imports: list[ImportRecord], routes: list[RouteRecord]) -> list[str]:
    entries = [item.path for item in files if Path(item.path).name.lower() in ENTRY_NAMES]
    route_files = sorted({route.file for route in routes})
    for route_file in route_files:
        if route_file not in entries:
            entries.append(route_file)
    for item in imports:
        if item.imported == "uvicorn" and item.file not in entries:
            entries.append(item.file)
    return entries[:20]


def suggest_test_commands(files: list[FileRecord], tech_stack: list[str]) -> list[str]:
    commands: list[str] = []
    file_names = {Path(item.path).name.lower() for item in files}
    if "pytest" in tech_stack or any(item.is_test for item in files):
        commands.append("python -m pytest")
    if "pyproject.toml" in file_names:
        commands.append("python -m pip install -e .")
    if "requirements.txt" in file_names:
        commands.append("python -m pip install -r requirements.txt")
    return commands


def render_tree(files: list[FileRecord], max_depth: int = 4, max_items: int = 200) -> str:
    tree: dict[str, dict] = {}
    for record in files[:max_items]:
        parts = record.path.split("/")[:max_depth]
        current = tree
        for part in parts:
            current = current.setdefault(part, {})

    lines: list[str] = []

    def walk(node: dict[str, dict], prefix: str = "") -> None:
        keys = sorted(node.keys())
        for index, key in enumerate(keys):
            connector = "└── " if index == len(keys) - 1 else "├── "
            lines.append(f"{prefix}{connector}{key}")
            extension = "    " if index == len(keys) - 1 else "│   "
            if node[key]:
                walk(node[key], prefix + extension)

    walk(tree)
    if len(files) > max_items:
        lines.append(f"... truncated, total files: {len(files)}")
    return "\n".join(lines)


def summarize_modules(files: list[FileRecord], symbols: list[SymbolRecord], routes: list[RouteRecord]) -> dict[str, dict[str, int]]:
    summary: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "symbols": 0, "routes": 0, "tests": 0})
    for file in files:
        summary[file.module]["files"] += 1
        if file.is_test:
            summary[file.module]["tests"] += 1
    for symbol in symbols:
        summary[symbol.module]["symbols"] += 1
    for route in routes:
        summary[route.module]["routes"] += 1
    return dict(sorted(summary.items()))
