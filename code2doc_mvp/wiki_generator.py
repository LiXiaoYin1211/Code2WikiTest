from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .generator import _json_for_prompt, write_json
from .llm import LLMClient
from .models import RepoAnalysis
from .wiki_planner import generate_wiki_plan

WIKI_PAGE_SYSTEM_PROMPT = """你是 Code2Wiki 页面生成助手。你只能基于页面级 scoped input 生成 Markdown。
要求：
1. 不要编造未出现在输入中的模块、函数、接口或依赖。
2. 模块页必须重点说明函数调用与引用关系。
3. 关键结论必须带 evidence，例如 file:line、route、函数名或 import。
4. 输出 Markdown 正文，不要包裹代码块。
"""

WIKI_PAGE_USER_TEMPLATE = """请生成 Wiki 页面。
页面信息：
{page_json}

页面输入：
{page_input_json}
"""


def _safe_path(path: str) -> str:
    return path.replace("\\", "/").lstrip("/")


def _repo_profile(analysis: RepoAnalysis) -> dict[str, Any]:
    return {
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
    }


def _module_payload(analysis: RepoAnalysis, module: str, module_graph: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo_profile": _repo_profile(analysis),
        "module": module_graph["modules"].get(module, {}),
        "function_refs": [item.to_dict() for item in analysis.function_refs if item.caller_module == module or item.callee_module == module][:160],
        "routes": [item.to_dict() for item in analysis.routes if item.module == module],
        "imports": [item.to_dict() for item in analysis.imports if item.module == module][:160],
    }


def build_wiki_page_input(page: dict[str, Any], analysis: RepoAnalysis, module_graph: dict[str, Any], plan_input: dict[str, Any]) -> dict[str, Any]:
    page_type = page.get("page_type", "overview")
    if page_type == "overview":
        return {
            "repo_profile": _repo_profile(analysis),
            "modules": plan_input.get("modules", {}),
            "top_routes": [item.to_dict() for item in analysis.routes[:30]],
            "top_dependencies": plan_input.get("dependency_summary_by_module", {}),
        }
    if page_type == "architecture":
        return {
            "repo_profile": _repo_profile(analysis),
            "module_graph": module_graph,
            "route_summary_by_module": plan_input.get("route_summary_by_module", {}),
            "dependency_summary_by_module": plan_input.get("dependency_summary_by_module", {}),
        }
    if page_type == "api":
        handler_names = {route.function for route in analysis.routes}
        return {
            "repo_profile": _repo_profile(analysis),
            "routes": [item.to_dict() for item in analysis.routes],
            "handler_function_refs": [item.to_dict() for item in analysis.function_refs if item.caller in handler_names][:160],
        }
    if page_type == "dependencies":
        dep_counts = Counter(item.imported.split(".")[0] for item in analysis.imports if item.imported and not item.imported.startswith("."))
        return {
            "repo_profile": _repo_profile(analysis),
            "dependency_summary": [[name, count] for name, count in dep_counts.most_common(100)],
            "imports_by_module": plan_input.get("dependency_summary_by_module", {}),
            "module_graph_edges": [edge for edge in module_graph.get("edges", []) if edge.get("reason") == "import"],
        }
    if page_type == "function_refs":
        refs_by_module: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for ref in analysis.function_refs:
            refs_by_module[ref.caller_module].append(ref.to_dict())
        return {
            "repo_profile": _repo_profile(analysis),
            "function_refs_by_module": {module: refs[:120] for module, refs in refs_by_module.items()},
            "cross_module_edges": [edge for edge in module_graph.get("edges", []) if edge.get("reason") == "function_call"],
        }
    if page_type == "module":
        module = page.get("module", "root")
        return _module_payload(analysis, module, module_graph)
    return {"repo_profile": _repo_profile(analysis), "page": page}


def render_static_wiki_page(page: dict[str, Any], page_input: dict[str, Any]) -> str:
    title = page.get("title") or page.get("page_id") or "Wiki page"
    page_type = page.get("page_type", "overview")
    if page_type == "module":
        module = page_input.get("module", {})
        refs = page_input.get("function_refs", [])
        routes = page_input.get("routes", [])
        return f"""# {title}

> Static Fallback：本页基于审计事实层生成。配置 LLM 后可获得更完整的 Wiki 解释。

## 模块概览

- 文件数：{len(module.get('files', []))}
- 路由数：{len(routes)}
- 关键函数数：{len(module.get('key_functions', []))}
- 类数量：{len(module.get('classes', []))}

## 函数调用与引用关系

共识别 {len(refs)} 条与本模块相关的函数调用/引用。详见 `intermediate/metadata/function_refs.json` 与 `module_graph.json`。

## Evidence

- 模块：`{page.get('module', '')}`
"""
    return f"""# {title}

> Static Fallback：本页基于审计事实层生成。配置 LLM 后可获得更完整的 Wiki 解释。

## 页面类型

- `{page_type}`

## Evidence

- 页面输入保存在 `intermediate/metadata/wiki_page_inputs/{page.get('page_id', 'page')}.json`
"""


def generate_wiki_page(page: dict[str, Any], page_input: dict[str, Any], wiki_dir: Path, llm_client: LLMClient | None, use_llm: bool) -> dict[str, Any]:
    rel_path = _safe_path(page.get("path") or f"{page.get('page_id', 'page')}.md")
    target = wiki_dir / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    markdown = render_static_wiki_page(page, page_input)
    status = "static_fallback"
    if use_llm and llm_client is not None:
        try:
            prompt = WIKI_PAGE_USER_TEMPLATE.format(page_json=_json_for_prompt(page), page_input_json=_json_for_prompt(page_input))
            markdown = llm_client.chat(WIKI_PAGE_SYSTEM_PROMPT, prompt, temperature=0.2)
            status = "generated"
        except Exception:
            status = "static_fallback"
    target.write_text(markdown, encoding="utf-8")
    return {"page_id": page.get("page_id"), "path": rel_path, "status": status}


def write_wiki_index(wiki_dir: Path, wiki_plan: dict[str, Any]) -> None:
    lines = [f"# {wiki_plan.get('wiki_title', '项目代码知识库')}", "", "## Navigation", ""]
    for page in wiki_plan.get("pages", []):
        title = page.get("title", page.get("page_id", "page"))
        path = _safe_path(page.get("path", ""))
        if path:
            lines.append(f"- [{title}]({path})")
    (wiki_dir / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (wiki_dir / "navigation.json").write_text(json.dumps(wiki_plan.get("navigation", []), ensure_ascii=False, indent=2), encoding="utf-8")


def generate_wiki(analysis: RepoAnalysis, output_dir: str | Path, llm_client: LLMClient | None, use_llm: bool = True) -> dict[str, Any]:
    out = Path(output_dir)
    metadata = out / "intermediate" / "metadata"
    page_inputs_dir = metadata / "wiki_page_inputs"
    page_inputs_dir.mkdir(parents=True, exist_ok=True)
    wiki_dir = out / "wiki"
    wiki_dir.mkdir(parents=True, exist_ok=True)

    wiki_plan, plan_input, module_graph = generate_wiki_plan(analysis, out, llm_client=llm_client, use_llm=use_llm)
    page_results: list[dict[str, Any]] = []
    for page in wiki_plan.get("pages", []):
        page_input = build_wiki_page_input(page, analysis, module_graph, plan_input)
        page_id = page.get("page_id", "page")
        write_json(page_inputs_dir / f"{page_id}.json", page_input)
        page_results.append(generate_wiki_page(page, page_input, wiki_dir, llm_client, use_llm))
    write_wiki_index(wiki_dir, wiki_plan)
    return {
        "wiki_dir": str(wiki_dir.resolve()),
        "wiki_plan": str((metadata / "wiki_plan.json").resolve()),
        "pages": page_results,
    }
