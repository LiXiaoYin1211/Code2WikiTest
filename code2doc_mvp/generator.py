from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .llm import LLMClient
from .models import FileRecord, ImportRecord, RepoAnalysis, RouteRecord, SymbolRecord
from .prompts import (
    CODE2DOC_SYSTEM_PROMPT,
    FINAL_API_DOC_TEMPLATE,
    FINAL_ARCHITECTURE_DOC_TEMPLATE,
    FINAL_DEPENDENCY_DOC_TEMPLATE,
    FINAL_MODULE_DOC_TEMPLATE,
    FINAL_REPOSITORY_DOC_TEMPLATE,
    PROMPT_VERSION,
)
from .quality import run_quality_checks
from .repo_map import render_tree, summarize_modules


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return ""
    escaped_rows = [[cell.replace("\n", " ") for cell in row] for row in rows]
    header = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    body = ["| " + " | ".join(row) + " |" for row in escaped_rows]
    return "\n".join([header, sep] + body)


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _json_for_prompt(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _group_by_module(analysis: RepoAnalysis) -> tuple[
    dict[str, list[FileRecord]],
    dict[str, list[SymbolRecord]],
    dict[str, list[RouteRecord]],
    dict[str, list[ImportRecord]],
]:
    files_by_module: dict[str, list[FileRecord]] = defaultdict(list)
    symbols_by_module: dict[str, list[SymbolRecord]] = defaultdict(list)
    routes_by_module: dict[str, list[RouteRecord]] = defaultdict(list)
    imports_by_module: dict[str, list[ImportRecord]] = defaultdict(list)
    for item in analysis.files:
        files_by_module[item.module].append(item)
    for item in analysis.symbols:
        symbols_by_module[item.module].append(item)
    for item in analysis.routes:
        routes_by_module[item.module].append(item)
    for item in analysis.imports:
        imports_by_module[item.module].append(item)
    return files_by_module, symbols_by_module, routes_by_module, imports_by_module


def _module_payload(
    module: str,
    files: list[FileRecord],
    symbols: list[SymbolRecord],
    routes: list[RouteRecord],
    imports: list[ImportRecord],
) -> dict[str, Any]:
    return {
        "module": module,
        "files": [item.to_dict() for item in files[:100]],
        "symbols": [item.to_dict() for item in symbols[:160]],
        "routes": [item.to_dict() for item in routes[:100]],
        "imports": [item.to_dict() for item in imports[:120]],
        "truncated": {
            "files": len(files) > 100,
            "symbols": len(symbols) > 160,
            "routes": len(routes) > 100,
            "imports": len(imports) > 120,
        },
    }


def build_repo_profile(analysis: RepoAnalysis) -> dict[str, Any]:
    return {
        "prompt_version": PROMPT_VERSION,
        "root": str(analysis.root),
        "tech_stack": analysis.tech_stack,
        "entry_candidates": analysis.entry_candidates,
        "test_commands": analysis.test_commands,
        "module_summary": summarize_modules(analysis.files, analysis.symbols, analysis.routes),
        "counts": {
            "files": len(analysis.files),
            "symbols": len(analysis.symbols),
            "routes": len(analysis.routes),
            "imports": len(analysis.imports),
            "function_refs": len(analysis.function_refs),
        },
        "truncated": {
            "files": len(analysis.files) > 200,
            "symbols": len(analysis.symbols) > 300,
            "routes": len(analysis.routes) > 200,
            "imports": len(analysis.imports) > 300,
        },
        "guardrails": [
            "Use only this structured intermediate result as evidence.",
            "Cite file paths, line numbers, route paths, symbols, or imports for key claims.",
            "Write evidence-insufficient statements when the metadata cannot support a conclusion.",
        ],
    }


def build_llm_input(analysis: RepoAnalysis) -> dict[str, Any]:
    files_by_module, symbols_by_module, routes_by_module, imports_by_module = _group_by_module(analysis)
    modules = {
        module: _module_payload(
            module,
            files_by_module[module],
            symbols_by_module.get(module, []),
            routes_by_module.get(module, []),
            imports_by_module.get(module, []),
        )
        for module in sorted(files_by_module)
    }
    return {
        "repo_profile": build_repo_profile(analysis),
        "modules": modules,
    }


def build_repository_input(llm_input: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo_profile": llm_input["repo_profile"],
        "modules": llm_input["modules"],
    }


def build_architecture_input(analysis: RepoAnalysis, llm_input: dict[str, Any]) -> dict[str, Any]:
    route_overview: dict[str, list[dict[str, Any]]] = defaultdict(list)
    import_overview: dict[str, Counter] = defaultdict(Counter)
    for route in analysis.routes:
        route_overview[route.module].append(route.to_dict())
    for item in analysis.imports:
        if item.imported:
            import_overview[item.module][item.imported.split(".")[0]] += 1
    return {
        "repo_profile": llm_input["repo_profile"],
        "route_overview": dict(route_overview),
        "dependency_overview": {
            module: [[name, count] for name, count in counter.most_common(30)]
            for module, counter in import_overview.items()
        },
    }


def build_api_input(analysis: RepoAnalysis, llm_input: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo_profile": llm_input["repo_profile"],
        "routes": [route.to_dict() for route in analysis.routes[:300]],
        "truncated": {"routes": len(analysis.routes) > 300},
    }


def build_dependency_input(analysis: RepoAnalysis, llm_input: dict[str, Any]) -> dict[str, Any]:
    dependency_counts = Counter(item.imported.split(".")[0] for item in analysis.imports if item.imported and not item.imported.startswith("."))
    return {
        "repo_profile": llm_input["repo_profile"],
        "dependency_summary": [[name, count] for name, count in dependency_counts.most_common(100)],
        "imports": [item.to_dict() for item in analysis.imports[:300]],
        "truncated": {"imports": len(analysis.imports) > 300},
    }


def build_module_input(module_payload: dict[str, Any]) -> dict[str, Any]:
    return {"module": module_payload}


def build_scoped_llm_inputs(analysis: RepoAnalysis, llm_input: dict[str, Any]) -> dict[str, Any]:
    return {
        "repository": build_repository_input(llm_input),
        "architecture": build_architecture_input(analysis, llm_input),
        "api_reference": build_api_input(analysis, llm_input),
        "dependencies": build_dependency_input(analysis, llm_input),
        "modules": {
            module: build_module_input(payload)
            for module, payload in llm_input["modules"].items()
        },
    }


def render_static_index(analysis: RepoAnalysis, final_note: str = "") -> str:
    module_summary = summarize_modules(analysis.files, analysis.symbols, analysis.routes)
    module_rows = [
        [name, str(data["files"]), str(data["symbols"]), str(data["routes"]), f"modules/{name}.md"]
        for name, data in module_summary.items()
    ]
    stack = ", ".join(analysis.tech_stack) if analysis.tech_stack else "未识别"
    commands = "\n".join(f"- `{command}`" for command in analysis.test_commands) or "- 未识别到测试命令"
    entries = "\n".join(f"- `{entry}`" for entry in analysis.entry_candidates) or "- 未识别到入口候选"
    note = f"\n> {final_note}\n" if final_note else ""
    return f"""# Code2Doc 项目知识库
{note}
## Project overview

- 仓库路径：`{analysis.root}`
- 技术栈：{stack}
- 文件数量：{len(analysis.files)}
- 符号数量：{len(analysis.symbols)}
- FastAPI 路由数量：{len(analysis.routes)}

## Quick navigation

- [最终仓库解析](repository_analysis.md)
- [架构说明](architecture.md)
- [API 文档](api_reference.md)
- [依赖说明](dependencies.md)
- [模块文档](modules/)

## Entry candidates

{entries}

## Suggested commands

{commands}

## Module index

{_md_table(["模块", "文件数", "符号数", "接口数", "文档"], module_rows) or "暂无模块信息。"}
"""


def render_repo_map(analysis: RepoAnalysis) -> str:
    language_rows = [[language, str(count)] for language, count in Counter(item.language for item in analysis.files).most_common()]
    config_rows = [[item.path, item.language] for item in analysis.files if item.is_config][:80]
    test_rows = [[item.path, item.language] for item in analysis.files if item.is_test][:80]
    return f"""# Repo map static intermediate

## Directory tree

```text
{render_tree(analysis.files)}
```

## Language statistics

{_md_table(["语言", "文件数"], language_rows)}

## Config files

{_md_table(["文件", "类型"], config_rows) or "未识别到配置文件。"}

## Test files

{_md_table(["文件", "类型"], test_rows) or "未识别到测试文件。"}

## Evidence

- 仓库扫描根路径：`{analysis.root}`
- 文件元数据：`intermediate/metadata/repo_map.json`
"""


def render_api_reference(routes: list[RouteRecord]) -> str:
    if not routes:
        return "# API reference static intermediate\n\n未识别到 FastAPI 路由。\n"
    rows = [[route.method, route.path, route.function, f"{route.file}:{route.line}", route.module] for route in routes]
    return f"""# API reference static intermediate

{_md_table(["方法", "路径", "Handler", "位置", "模块"], rows)}
"""


def render_dependencies(imports: list[ImportRecord]) -> str:
    external = Counter(item.imported.split(".")[0] for item in imports if item.imported and not item.imported.startswith("."))
    rows = [[name, str(count)] for name, count in external.most_common(100)]
    evidence_rows = [[item.imported, f"{item.file}:{item.line}", item.module] for item in imports[:240]]
    return f"""# Dependencies static intermediate

## Imported packages

{_md_table(["依赖", "出现次数"], rows) or "未识别到导入依赖。"}

## Import evidence

{_md_table(["导入", "位置", "模块"], evidence_rows) or "暂无导入证据。"}
"""


def render_module_doc(
    module: str,
    files: list[FileRecord],
    symbols: list[SymbolRecord],
    routes: list[RouteRecord],
    imports: list[ImportRecord],
    title_suffix: str = "static intermediate",
) -> str:
    key_files = [[item.path, item.language, str(item.size), "是" if item.is_test else "否"] for item in files]
    symbol_rows = [[item.kind, item.name, item.signature, f"{item.file}:{item.start_line}-{item.end_line}"] for item in symbols]
    route_rows = [[item.method, item.path, item.function, f"{item.file}:{item.line}"] for item in routes]
    dependency_rows = [[item.imported, f"{item.file}:{item.line}"] for item in imports[:100]]
    evidence = "\n".join(f"- `{item.path}`" for item in files[:40]) or "- 未识别到文件"
    return f"""# Module: {module} {title_suffix}

## Key files

{_md_table(["文件", "语言", "大小 bytes", "测试文件"], key_files) or "暂无文件。"}

## Public interfaces

{_md_table(["方法", "路径", "Handler", "位置"], route_rows) or "未识别到 HTTP 路由。"}

## Symbols

{_md_table(["类型", "名称", "签名", "位置"], symbol_rows[:160]) or "未识别到符号。"}

## Dependencies

{_md_table(["导入", "位置"], dependency_rows) or "未识别到导入依赖。"}

## Evidence

{evidence}
"""


def render_static_repository_analysis(analysis: RepoAnalysis) -> str:
    return f"""# 仓库解析报告（Static Fallback）

> 本文档由静态中间结果降级生成，不是 LLM 最终解析。请优先配置 `.env` 中的 `DEEPSEEK_API_KEY` 以生成完整最终 Doc。

## 1. 项目概览

- 仓库路径：`{analysis.root}`
- 技术栈：{', '.join(analysis.tech_stack) if analysis.tech_stack else '未识别'}
- 文件数量：{len(analysis.files)}
- 函数/类数量：{len(analysis.symbols)}
- FastAPI 路由数量：{len(analysis.routes)}

## 2. 中间结果位置

- 文件扫描：`../intermediate/metadata/repo_map.json`
- AST 符号：`../intermediate/metadata/symbols.json`
- AST 路由：`../intermediate/metadata/routes.json`
- AST 依赖：`../intermediate/metadata/imports.json`
- RepoAnalysis：`../intermediate/metadata/analysis.json`

## 3. Evidence

- `../intermediate/metadata/analysis.json`
"""


def _call_llm(llm_client: LLMClient | None, user_prompt: str, fallback: str, llm_output: dict[str, Any], key: str) -> str:
    if llm_client is None:
        llm_output["errors"].append(f"{key}: no LLM client configured, static fallback used")
        return fallback
    try:
        text = llm_client.chat(CODE2DOC_SYSTEM_PROMPT, user_prompt, temperature=0.2)
        llm_output["documents"][key] = {"status": "generated"}
        return text
    except Exception as exc:  # pragma: no cover - network/client dependent
        llm_output["errors"].append(f"{key}: {exc}")
        llm_output["documents"][key] = {"status": "fallback", "error": str(exc)}
        return fallback


def write_intermediate_artifacts(
    analysis: RepoAnalysis,
    output_dir: str | Path,
    llm_input: dict[str, Any],
    llm_output: dict[str, Any] | None = None,
    scoped_inputs: dict[str, Any] | None = None,
) -> dict[str, str]:
    out = Path(output_dir)
    intermediate = out / "intermediate"
    metadata = intermediate / "metadata"
    llm_inputs_dir = metadata / "llm_inputs"
    llm_inputs_modules_dir = llm_inputs_dir / "modules"
    static_docs = intermediate / "static_docs"
    static_modules = static_docs / "modules"
    metadata.mkdir(parents=True, exist_ok=True)
    llm_inputs_modules_dir.mkdir(parents=True, exist_ok=True)
    static_modules.mkdir(parents=True, exist_ok=True)

    files_by_module, symbols_by_module, routes_by_module, imports_by_module = _group_by_module(analysis)
    scoped = scoped_inputs or build_scoped_llm_inputs(analysis, llm_input)

    write_json(metadata / "repo_map.json", [item.to_dict() for item in analysis.files])
    write_json(metadata / "symbols.json", [item.to_dict() for item in analysis.symbols])
    write_json(metadata / "routes.json", [item.to_dict() for item in analysis.routes])
    write_json(metadata / "imports.json", [item.to_dict() for item in analysis.imports])
    write_json(metadata / "function_refs.json", [item.to_dict() for item in analysis.function_refs])
    write_json(metadata / "analysis.json", analysis.to_dict())
    write_json(metadata / "llm_input.json", llm_input)
    write_json(metadata / "llm_output.json", llm_output or {"status": "not_generated_yet"})
    write_json(llm_inputs_dir / "repository.json", scoped["repository"])
    write_json(llm_inputs_dir / "architecture.json", scoped["architecture"])
    write_json(llm_inputs_dir / "api_reference.json", scoped["api_reference"])
    write_json(llm_inputs_dir / "dependencies.json", scoped["dependencies"])
    for module, payload in scoped["modules"].items():
        write_json(llm_inputs_modules_dir / f"{module}.json", payload)

    (static_docs / "repo_map.md").write_text(render_repo_map(analysis), encoding="utf-8")
    (static_docs / "api_reference.md").write_text(render_api_reference(analysis.routes), encoding="utf-8")
    (static_docs / "dependencies.md").write_text(render_dependencies(analysis.imports), encoding="utf-8")
    (static_docs / "index.md").write_text(render_static_index(analysis, "静态扫描与 AST 解析中间文档，不是最终 LLM Doc。"), encoding="utf-8")

    for module in sorted(files_by_module):
        doc = render_module_doc(
            module,
            files_by_module[module],
            symbols_by_module.get(module, []),
            routes_by_module.get(module, []),
            imports_by_module.get(module, []),
        )
        (static_modules / f"{module}.md").write_text(doc, encoding="utf-8")

    return {
        "intermediate_dir": str(intermediate.resolve()),
        "metadata_dir": str(metadata.resolve()),
        "static_docs_dir": str(static_docs.resolve()),
    }


def generate_final_docs(
    analysis: RepoAnalysis,
    output_dir: str | Path,
    llm_client: LLMClient | None,
    llm_input: dict[str, Any],
    use_llm: bool = True,
    scoped_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    out = Path(output_dir)
    final_dir = out / "final"
    modules_dir = final_dir / "modules"
    final_dir.mkdir(parents=True, exist_ok=True)
    modules_dir.mkdir(parents=True, exist_ok=True)

    scoped = scoped_inputs or build_scoped_llm_inputs(analysis, llm_input)
    effective_client = llm_client if use_llm else None
    status = "generated" if effective_client is not None else "static_fallback"
    llm_output: dict[str, Any] = {
        "enabled": effective_client is not None,
        "status": status,
        "prompt_version": PROMPT_VERSION,
        "documents": {},
        "errors": [],
    }

    repository_doc = _call_llm(
        effective_client,
        FINAL_REPOSITORY_DOC_TEMPLATE.format(llm_input_json=_json_for_prompt(scoped["repository"])),
        render_static_repository_analysis(analysis),
        llm_output,
        "repository_analysis.md",
    )
    architecture_doc = _call_llm(
        effective_client,
        FINAL_ARCHITECTURE_DOC_TEMPLATE.format(llm_input_json=_json_for_prompt(scoped["architecture"])),
        render_static_repository_analysis(analysis).replace("# 仓库解析报告", "# Architecture"),
        llm_output,
        "architecture.md",
    )
    api_doc = _call_llm(
        effective_client,
        FINAL_API_DOC_TEMPLATE.format(llm_input_json=_json_for_prompt(scoped["api_reference"])),
        render_api_reference(analysis.routes).replace("static intermediate", "Static Fallback"),
        llm_output,
        "api_reference.md",
    )
    dependency_doc = _call_llm(
        effective_client,
        FINAL_DEPENDENCY_DOC_TEMPLATE.format(llm_input_json=_json_for_prompt(scoped["dependencies"])),
        render_dependencies(analysis.imports).replace("static intermediate", "Static Fallback"),
        llm_output,
        "dependencies.md",
    )

    (final_dir / "repository_analysis.md").write_text(repository_doc, encoding="utf-8")
    (final_dir / "architecture.md").write_text(architecture_doc, encoding="utf-8")
    (final_dir / "api_reference.md").write_text(api_doc, encoding="utf-8")
    (final_dir / "dependencies.md").write_text(dependency_doc, encoding="utf-8")

    files_by_module, symbols_by_module, routes_by_module, imports_by_module = _group_by_module(analysis)
    for module in sorted(files_by_module):
        fallback = render_module_doc(
            module,
            files_by_module[module],
            symbols_by_module.get(module, []),
            routes_by_module.get(module, []),
            imports_by_module.get(module, []),
            title_suffix="Static Fallback",
        )
        doc = _call_llm(
            effective_client,
            FINAL_MODULE_DOC_TEMPLATE.format(module=module, module_json=_json_for_prompt(scoped["modules"][module])),
            fallback,
            llm_output,
            f"modules/{module}.md",
        )
        (modules_dir / f"{module}.md").write_text(doc, encoding="utf-8")

    (final_dir / "index.md").write_text(
        render_static_index(analysis, "这是最终 Code2Doc 入口；具体正文见 repository_analysis.md。"),
        encoding="utf-8",
    )

    quality = run_quality_checks(final_dir)
    llm_output["quality"] = quality
    write_json(out / "intermediate" / "metadata" / "llm_output.json", llm_output)
    write_json(out / "run.json", {
        "root": str(analysis.root),
        "output_dir": str(out.resolve()),
        "intermediate_dir": str((out / "intermediate").resolve()),
        "final_dir": str(final_dir.resolve()),
        "final_doc": str((final_dir / "repository_analysis.md").resolve()),
        "llm": {
            "enabled": llm_output["enabled"],
            "status": llm_output["status"],
            "prompt_version": PROMPT_VERSION,
        },
        "quality": quality,
    })
    return {
        "final_dir": str(final_dir.resolve()),
        "final_doc": str((final_dir / "repository_analysis.md").resolve()),
        "llm_output": llm_output,
        "quality": quality,
    }


def generate_markdown_docs(
    analysis: RepoAnalysis,
    output_dir: str | Path,
    llm_client: LLMClient | None = None,
    use_llm: bool = True,
) -> dict:
    llm_input = build_llm_input(analysis)
    scoped_inputs = build_scoped_llm_inputs(analysis, llm_input)
    write_intermediate_artifacts(analysis, output_dir, llm_input, scoped_inputs=scoped_inputs)
    final_result = generate_final_docs(analysis, output_dir, llm_client=llm_client, llm_input=llm_input, use_llm=use_llm, scoped_inputs=scoped_inputs)
    write_intermediate_artifacts(analysis, output_dir, llm_input, final_result["llm_output"], scoped_inputs=scoped_inputs)
    return final_result["quality"]
