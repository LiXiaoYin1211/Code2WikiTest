from __future__ import annotations

import json
from pathlib import Path

from .generator import build_llm_input, generate_final_docs, write_intermediate_artifacts
from .llm import LLMClient, build_llm_client
from .models import FunctionRefRecord, ImportRecord, RepoAnalysis, RouteRecord, SymbolRecord
from .parser import parse_python_file
from .repo_map import detect_entry_candidates, detect_tech_stack, suggest_test_commands
from .scanner import scan_repository
from .wiki_generator import generate_wiki


def analyze_repository(root: str | Path) -> RepoAnalysis:
    root_path = Path(root).resolve()
    files = scan_repository(root_path)
    symbols: list[SymbolRecord] = []
    routes: list[RouteRecord] = []
    imports: list[ImportRecord] = []
    function_refs: list[FunctionRefRecord] = []

    for file in files:
        if file.language == "Python":
            file_symbols, file_routes, file_imports, file_function_refs = parse_python_file(root_path, file.path)
            symbols.extend(file_symbols)
            routes.extend(file_routes)
            imports.extend(file_imports)
            function_refs.extend(file_function_refs)

    tech_stack = detect_tech_stack(files, imports)
    entry_candidates = detect_entry_candidates(files, imports, routes)
    test_commands = suggest_test_commands(files, tech_stack)
    return RepoAnalysis(
        root=root_path,
        files=files,
        symbols=sorted(symbols, key=lambda item: (item.file, item.start_line, item.name)),
        routes=sorted(routes, key=lambda item: (item.file, item.line, item.path)),
        imports=sorted(imports, key=lambda item: (item.file, item.line, item.imported)),
        function_refs=sorted(function_refs, key=lambda item: (item.caller_file, item.line, item.caller, item.callee_raw)),
        tech_stack=tech_stack,
        entry_candidates=entry_candidates,
        test_commands=test_commands,
    )


def analyze_to_docs(
    root: str | Path,
    output_dir: str | Path,
    use_llm: bool = True,
    llm_provider: str = "deepseek",
    llm_api_key: str | None = None,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    env_file: str | Path | None = None,
    llm_client: LLMClient | None = None,
) -> dict:
    root_path = Path(root).resolve()
    out = Path(output_dir).resolve()
    analysis = analyze_repository(root_path)
    llm_input = build_llm_input(analysis)
    write_intermediate_artifacts(analysis, out, llm_input)

    client = llm_client
    if use_llm and client is None:
        client = build_llm_client(
            provider=llm_provider,
            api_key=llm_api_key,
            base_url=llm_base_url,
            model=llm_model,
            repo_root=root_path,
            env_file=env_file,
        )

    final_result = generate_final_docs(analysis, out, llm_client=client, llm_input=llm_input, use_llm=use_llm)
    wiki_result = generate_wiki(analysis, out, llm_client=client, use_llm=use_llm)
    write_intermediate_artifacts(analysis, out, llm_input, final_result["llm_output"])

    run_path = out / "run.json"
    run_data = json.loads(run_path.read_text(encoding="utf-8")) if run_path.exists() else {}
    run_data["wiki"] = wiki_result
    run_path.write_text(json.dumps(run_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "root": str(root_path),
        "output_dir": str(out),
        "intermediate_dir": str((out / "intermediate").resolve()),
        "final_dir": final_result["final_dir"],
        "final_doc": final_result["final_doc"],
        "wiki_dir": wiki_result["wiki_dir"],
        "wiki_plan": wiki_result["wiki_plan"],
        "files": len(analysis.files),
        "symbols": len(analysis.symbols),
        "routes": len(analysis.routes),
        "function_refs": len(analysis.function_refs),
        "tech_stack": analysis.tech_stack,
        "llm": {
            "enabled": bool(use_llm and client),
            "requested": use_llm,
            "provider": llm_provider,
            "status": final_result["llm_output"].get("status", "unknown"),
        },
        "quality": final_result["quality"],
        "run": run_data,
    }
