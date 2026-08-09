from __future__ import annotations

import hashlib
from pathlib import Path

from .models import FileRecord

IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "dist",
    "build",
    "target",
    ".idea",
    ".vscode",
}

CONFIG_NAMES = {
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "setup.py",
    "setup.cfg",
    "tox.ini",
    ".env.example",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
}

LANG_BY_SUFFIX = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C/C++ Header",
    ".hpp": "C++ Header",
    ".md": "Markdown",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".json": "JSON",
    ".toml": "TOML",
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def detect_language(path: Path) -> str:
    return LANG_BY_SUFFIX.get(path.suffix.lower(), "Other")


def module_name_for(rel_path: str) -> str:
    parts = rel_path.split("/")
    if len(parts) == 1:
        return "root"
    if parts[0] in {"src", "app", "backend", "service", "services"} and len(parts) > 2:
        return parts[1]
    return parts[0]


def is_test_file(rel_path: str) -> bool:
    lowered = rel_path.lower()
    name = Path(rel_path).name.lower()
    return lowered.startswith("tests/") or "/tests/" in lowered or name.startswith("test_") or name.endswith("_test.py")


def is_config_file(path: Path) -> bool:
    name = path.name.lower()
    return name in CONFIG_NAMES or name.startswith(".") and name.endswith(("rc", "toml", "yaml", "yml", "json"))


def scan_repository(root: str | Path, max_file_size: int = 1024 * 1024) -> list[FileRecord]:
    root_path = Path(root).resolve()
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError(f"Repository path does not exist or is not a directory: {root_path}")

    records: list[FileRecord] = []
    for path in root_path.rglob("*"):
        if not path.is_file():
            continue
        rel = normalize_rel(path, root_path)
        if any(part in IGNORE_DIRS for part in rel.split("/")):
            continue
        size = path.stat().st_size
        if size > max_file_size:
            continue
        records.append(
            FileRecord(
                path=rel,
                language=detect_language(path),
                size=size,
                sha256=file_sha256(path),
                is_test=is_test_file(rel),
                is_config=is_config_file(path),
                module=module_name_for(rel),
            )
        )
    return sorted(records, key=lambda item: item.path)
