from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class FileRecord:
    path: str
    language: str
    size: int
    sha256: str
    is_test: bool = False
    is_config: bool = False
    module: str = "root"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SymbolRecord:
    name: str
    kind: str
    file: str
    start_line: int
    end_line: int
    signature: str = ""
    docstring: str = ""
    module: str = "root"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RouteRecord:
    method: str
    path: str
    function: str
    file: str
    line: int
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    module: str = "root"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ImportRecord:
    file: str
    module: str
    imported: str
    line: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FunctionRefRecord:
    caller: str
    caller_file: str
    caller_module: str
    caller_line: int
    callee: str
    callee_raw: str
    line: int
    callee_module: str = ""
    ref_kind: str = "unknown"
    confidence: str = "low"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RepoAnalysis:
    root: Path
    files: list[FileRecord]
    symbols: list[SymbolRecord]
    routes: list[RouteRecord]
    imports: list[ImportRecord]
    tech_stack: list[str]
    entry_candidates: list[str]
    test_commands: list[str]
    function_refs: list[FunctionRefRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": str(self.root),
            "files": [item.to_dict() for item in self.files],
            "symbols": [item.to_dict() for item in self.symbols],
            "routes": [item.to_dict() for item in self.routes],
            "imports": [item.to_dict() for item in self.imports],
            "function_refs": [item.to_dict() for item in self.function_refs],
            "tech_stack": self.tech_stack,
            "entry_candidates": self.entry_candidates,
            "test_commands": self.test_commands,
        }
