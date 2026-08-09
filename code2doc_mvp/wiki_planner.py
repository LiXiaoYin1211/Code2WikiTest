from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .graph import build_module_graph, build_wiki_plan_input
from .llm import LLMClient
from .models import RepoAnalysis

WIKI_PLAN_SYSTEM_PROMPT = """你是 Code2Wiki 规划助手。你只能基于结构化审计事实规划 Wiki 结构。
要求：
1. 只输出合法 JSON，不要输出 Markdown。
2. 不要编造不存在的模块、文件、函数或接口。
3. 每个模块都要有模块页，模块页必须包含函数调用与引用关系章节。
4. API、依赖、函数引用索引页面必须在 pages 中体现。
5. 页面路径必须相对 wiki/ 目录。
"""

WIKI_PLAN_USER_TEMPLATE = """请基于下面的 wiki_plan_input 规划 Code2Wiki 页面结构。
输出 JSON 格式：
{
  "wiki_title": "项目代码知识库",
  "navigation": [{"title": "项目总览", "path": "overview.md", "page_id": "overview"}],
  "pages": [{"page_id": "overview", "title": "项目总览", "path": "overview.md", "page_type": "overview"}]
}

wiki_plan_input:
{plan_input_json}
"""


def default_wiki_plan(analysis: RepoAnalysis, module_graph: dict[str, Any]) -> dict[str, Any]:
    pages: list[dict[str, Any]] = [
        {"page_id": "overview", "title": "项目总览", "path": "overview.md", "page_type": "overview"},
        {"page_id": "architecture", "title": "架构与模块关系", "path": "architecture.md", "page_type": "architecture"},
        {"page_id": "api", "title": "接口文档", "path": "api/index.md", "page_type": "api"},
        {"page_id": "dependencies", "title": "依赖关系", "path": "dependencies.md", "page_type": "dependencies"},
        {"page_id": "function_refs", "title": "函数调用与引用", "path": "function_refs.md", "page_type": "function_refs"},
    ]
    module_children: list[dict[str, Any]] = []
    for module in sorted(module_graph["modules"]):
        page = {
            "page_id": f"module_{module}",
            "title": f"{module} 模块",
            "path": f"modules/{module}.md",
            "page_type": "module",
            "module": module,
            "sections": ["模块职责", "关键文件", "对外接口/路由", "关键函数与类", "函数调用与引用关系", "依赖与协作", "Evidence"],
        }
        pages.append(page)
        module_children.append({"title": page["title"], "path": page["path"], "page_id": page["page_id"]})
    return {
        "wiki_title": "项目代码知识库",
        "navigation": [
            {"title": "项目总览", "path": "overview.md", "page_id": "overview"},
            {"title": "架构与模块关系", "path": "architecture.md", "page_id": "architecture"},
            {"title": "接口文档", "path": "api/index.md", "page_id": "api"},
            {"title": "模块文档", "children": module_children},
            {"title": "依赖关系", "path": "dependencies.md", "page_id": "dependencies"},
            {"title": "函数调用与引用", "path": "function_refs.md", "page_id": "function_refs"},
        ],
        "pages": pages,
    }


def validate_wiki_plan(plan: dict[str, Any], module_graph: dict[str, Any]) -> dict[str, Any]:
    pages = plan.get("pages") or []
    known_modules = set(module_graph["modules"].keys())
    existing_page_ids = {page.get("page_id") for page in pages}
    if "overview" not in existing_page_ids:
        pages.insert(0, {"page_id": "overview", "title": "项目总览", "path": "overview.md", "page_type": "overview"})
    for module in sorted(known_modules):
        page_id = f"module_{module}"
        if page_id not in {page.get("page_id") for page in pages}:
            pages.append({"page_id": page_id, "title": f"{module} 模块", "path": f"modules/{module}.md", "page_type": "module", "module": module})
    plan["pages"] = pages
    plan.setdefault("wiki_title", "项目代码知识库")
    plan.setdefault("navigation", [{"title": page.get("title", page.get("page_id", "page")), "path": page.get("path", ""), "page_id": page.get("page_id", "")} for page in pages])
    return plan


def generate_wiki_plan(analysis: RepoAnalysis, output_dir: str | Path, llm_client: LLMClient | None, use_llm: bool = True) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    module_graph = build_module_graph(analysis)
    plan_input = build_wiki_plan_input(analysis, module_graph)
    plan = default_wiki_plan(analysis, module_graph)
    if use_llm and llm_client is not None:
        try:
            prompt = WIKI_PLAN_USER_TEMPLATE.format(plan_input_json=json.dumps(plan_input, ensure_ascii=False, indent=2))
            text = llm_client.chat(WIKI_PLAN_SYSTEM_PROMPT, prompt, temperature=0.1)
            plan = json.loads(text)
        except Exception:
            plan = default_wiki_plan(analysis, module_graph)
    plan = validate_wiki_plan(plan, module_graph)
    metadata = Path(output_dir) / "intermediate" / "metadata"
    metadata.mkdir(parents=True, exist_ok=True)
    (metadata / "module_graph.json").write_text(json.dumps(module_graph, ensure_ascii=False, indent=2), encoding="utf-8")
    (metadata / "wiki_plan_input.json").write_text(json.dumps(plan_input, ensure_ascii=False, indent=2), encoding="utf-8")
    (metadata / "wiki_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return plan, plan_input, module_graph
