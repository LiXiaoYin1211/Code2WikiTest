from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .models import RepoAnalysis


def _empty_module() -> dict[str, Any]:
    return {
        "files": [],
        "routes": [],
        "key_functions": [],
        "classes": [],
        "imports_from": [],
        "external_imports": [],
        "calls_to": [],
        "external_calls": [],
        "called_by": [],
    }


def _module_from_import(imported: str) -> str:
    if imported.startswith("."):
        parts = [part for part in imported.split(".") if part]
        return parts[0] if parts else "relative"
    return imported.split(".")[0] if imported else ""


def _normalize_internal_target(target: str, known_modules: set[str]) -> str:
    cleaned = target.strip(".")
    if cleaned in known_modules:
        return cleaned
    first = cleaned.split(".")[0] if cleaned else ""
    return first if first in known_modules else ""


def build_module_graph(analysis: RepoAnalysis) -> dict[str, Any]:
    known_modules = sorted({file.module for file in analysis.files} | {symbol.module for symbol in analysis.symbols} | {route.module for route in analysis.routes})
    modules: dict[str, dict[str, Any]] = {name: _empty_module() for name in known_modules}
    edges: dict[tuple[str, str, str], dict[str, Any]] = {}

    for file in analysis.files:
        modules.setdefault(file.module, _empty_module())["files"].append(file.path)
    for route in analysis.routes:
        modules.setdefault(route.module, _empty_module())["routes"].append(route.to_dict())
    for symbol in analysis.symbols:
        if symbol.kind == "class":
            modules.setdefault(symbol.module, _empty_module())["classes"].append(symbol.to_dict())
        else:
            modules.setdefault(symbol.module, _empty_module())["key_functions"].append(symbol.to_dict())
    for item in analysis.imports:
        source = item.module
        target = _normalize_internal_target(_module_from_import(item.imported), set(modules))
        if target:
            modules[source]["imports_from"].append(target)
            key = (source, target, "import")
            edges.setdefault(key, {"source": source, "target": target, "reason": "import", "evidence": []})
            edges[key]["evidence"].append(f"{item.file}:{item.line}")
        elif item.imported:
            modules.setdefault(source, _empty_module())["external_imports"].append(item.imported.split(".")[0])
    for ref in analysis.function_refs:
        source = ref.caller_module
        target = _normalize_internal_target(ref.callee_module or ref.callee.split(".")[0], set(modules))
        modules.setdefault(source, _empty_module())["calls_to"].append(ref.to_dict())
        if target:
            modules[target]["called_by"].append(ref.to_dict())
            key = (source, target, "function_call")
            edges.setdefault(key, {"source": source, "target": target, "reason": "function_call", "evidence": []})
            edges[key]["evidence"].append(f"{ref.caller_file}:{ref.line}")
        else:
            modules[source]["external_calls"].append(ref.to_dict())

    normalized_modules: dict[str, dict[str, Any]] = {}
    for name, data in modules.items():
        normalized_modules[name] = {
            "files": sorted(set(data["files"])),
            "routes": data["routes"][:100],
            "key_functions": data["key_functions"][:120],
            "classes": data["classes"][:120],
            "imports_from": [item for item, _ in Counter(data["imports_from"]).most_common(50)],
            "external_imports": [item for item, _ in Counter(data["external_imports"]).most_common(50)],
            "calls_to": data["calls_to"][:120],
            "external_calls": data["external_calls"][:120],
            "called_by": data["called_by"][:120],
        }
    return {
        "modules": dict(sorted(normalized_modules.items())),
        "edges": list(edges.values()),
    }


def build_wiki_plan_input(analysis: RepoAnalysis, module_graph: dict[str, Any]) -> dict[str, Any]:
    route_summary: dict[str, list[dict[str, Any]]] = defaultdict(list)
    dependency_summary: dict[str, Counter] = defaultdict(Counter)
    function_ref_summary: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for route in analysis.routes:
        route_summary[route.module].append(route.to_dict())
    for item in analysis.imports:
        if item.imported:
            dependency_summary[item.module][item.imported.split(".")[0]] += 1
    for ref in analysis.function_refs:
        function_ref_summary[ref.caller_module].append(ref.to_dict())
    return {
        "repo_profile": {
            "root": str(analysis.root),
            "tech_stack": analysis.tech_stack,
            "entry_candidates": analysis.entry_candidates,
            "test_commands": analysis.test_commands,
            "counts": {
                "files": len(analysis.files),
                "symbols": len(analysis.symbols),
                "routes": len(analysis.routes),
                "imports": len(analysis.imports),
                "function_refs": len(analysis.function_refs),
            },
        },
        "modules": {
            name: {
                "file_count": len(data["files"]),
                "route_count": len(data["routes"]),
                "function_count": len(data["key_functions"]),
                "class_count": len(data["classes"]),
                "imports_from": data["imports_from"][:20],
                "external_imports": data["external_imports"][:20],
            }
            for name, data in module_graph["modules"].items()
        },
        "route_summary_by_module": dict(route_summary),
        "dependency_summary_by_module": {
            module: [[name, count] for name, count in counter.most_common(30)]
            for module, counter in dependency_summary.items()
        },
        "function_ref_summary_by_module": {
            module: refs[:80]
            for module, refs in function_ref_summary.items()
        },
        "module_graph_edges": module_graph["edges"][:200],
    }
