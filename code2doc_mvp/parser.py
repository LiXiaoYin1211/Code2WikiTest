from __future__ import annotations

import ast
from pathlib import Path

from .models import FunctionRefRecord, ImportRecord, RouteRecord, SymbolRecord
from .scanner import module_name_for

HTTP_METHODS = {"get", "post", "put", "delete", "patch", "options", "head"}


def _safe_end_lineno(node: ast.AST) -> int:
    return int(getattr(node, "end_lineno", getattr(node, "lineno", 1)) or 1)


def _signature_for_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args: list[str] = []
    all_args = list(node.args.posonlyargs) + list(node.args.args)
    for arg in all_args:
        args.append(arg.arg)
    if node.args.vararg:
        args.append("*" + node.args.vararg.arg)
    for arg in node.args.kwonlyargs:
        args.append(arg.arg)
    if node.args.kwarg:
        args.append("**" + node.args.kwarg.arg)
    prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
    return f"{prefix}{node.name}({', '.join(args)})"


def _decorator_name(decorator: ast.AST) -> tuple[str, ast.Call | None]:
    call = decorator if isinstance(decorator, ast.Call) else None
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Attribute):
        return target.attr, call
    if isinstance(target, ast.Name):
        return target.id, call
    return "", call


def _const_string(node: ast.AST | None) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _list_of_strings(node: ast.AST | None) -> list[str]:
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_const_string(item) for item in node.elts if _const_string(item)]
    value = _const_string(node)
    return [value] if value else []


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _call_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    if isinstance(node, ast.Call):
        return _call_name(node.func)
    if isinstance(node, ast.Subscript):
        return _call_name(node.value)
    return ""


def _extract_route_from_decorator(
    decorator: ast.AST,
    function_name: str,
    rel_path: str,
    line: int,
) -> RouteRecord | None:
    name, call = _decorator_name(decorator)
    if name.lower() not in HTTP_METHODS or call is None:
        return None
    route_path = _const_string(call.args[0]) if call.args else ""
    if not route_path:
        return None
    tags: list[str] = []
    summary = ""
    for keyword in call.keywords:
        if keyword.arg == "tags":
            tags = _list_of_strings(keyword.value)
        if keyword.arg == "summary":
            summary = _const_string(keyword.value)
    return RouteRecord(
        method=name.upper(),
        path=route_path,
        function=function_name,
        file=rel_path,
        line=line,
        tags=tags,
        summary=summary,
        module=module_name_for(rel_path),
    )


def _import_alias_map(imports: list[ImportRecord]) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for item in imports:
        name = item.imported.split(".")[-1]
        if name:
            aliases[name] = item.imported
        root = item.imported.split(".")[0]
        if root:
            aliases.setdefault(root, item.imported)
    return aliases


def _extract_function_refs(
    rel_path: str,
    module: str,
    tree: ast.AST,
    imports: list[ImportRecord],
    local_functions: set[str],
) -> list[FunctionRefRecord]:
    refs: list[FunctionRefRecord] = []
    aliases = _import_alias_map(imports)
    function_nodes = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for function in function_nodes:
        for node in ast.walk(function):
            if not isinstance(node, ast.Call):
                continue
            if node.func in function.decorator_list:
                continue
            callee_raw = _call_name(node.func)
            if not callee_raw:
                continue
            callee_root = callee_raw.split(".")[0]
            callee = callee_raw
            callee_module = ""
            ref_kind = "unknown"
            confidence = "low"
            if callee_raw in local_functions or callee_root in local_functions:
                ref_kind = "local_call"
                confidence = "high"
                callee = callee_root
                callee_module = module
            elif callee_root in aliases:
                ref_kind = "imported_call" if "." not in callee_raw else "attribute_call"
                imported = aliases[callee_root]
                suffix = callee_raw[len(callee_root):]
                callee = imported + suffix
                callee_module = imported.rsplit(".", 1)[0] if "." in imported else imported
                confidence = "medium"
            elif "." in callee_raw:
                ref_kind = "attribute_call"
                confidence = "low"
            refs.append(
                FunctionRefRecord(
                    caller=function.name,
                    caller_file=rel_path,
                    caller_module=module,
                    caller_line=int(function.lineno),
                    callee=callee,
                    callee_raw=callee_raw,
                    callee_module=callee_module,
                    ref_kind=ref_kind,
                    line=int(getattr(node, "lineno", function.lineno)),
                    confidence=confidence,
                )
            )
    return refs


def parse_python_file(root: str | Path, rel_path: str) -> tuple[list[SymbolRecord], list[RouteRecord], list[ImportRecord], list[FunctionRefRecord]]:
    full_path = Path(root) / rel_path
    try:
        source = full_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        source = full_path.read_text(encoding="utf-8", errors="ignore")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [], [], [], []

    symbols: list[SymbolRecord] = []
    routes: list[RouteRecord] = []
    imports: list[ImportRecord] = []
    module = module_name_for(rel_path)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(ImportRecord(file=rel_path, module=module, imported=alias.name, line=int(node.lineno)))
        elif isinstance(node, ast.ImportFrom):
            package = "." * int(node.level) + (node.module or "")
            for alias in node.names:
                imported = f"{package}.{alias.name}" if package else alias.name
                imports.append(ImportRecord(file=rel_path, module=module, imported=imported, line=int(node.lineno)))

    local_functions: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local_functions.add(node.name)
            symbols.append(
                SymbolRecord(
                    name=node.name,
                    kind="async_function" if isinstance(node, ast.AsyncFunctionDef) else "function",
                    file=rel_path,
                    start_line=int(node.lineno),
                    end_line=_safe_end_lineno(node),
                    signature=_signature_for_function(node),
                    docstring=ast.get_docstring(node) or "",
                    module=module,
                )
            )
            for decorator in node.decorator_list:
                route = _extract_route_from_decorator(decorator, node.name, rel_path, int(node.lineno))
                if route:
                    routes.append(route)
        elif isinstance(node, ast.ClassDef):
            bases = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    bases.append(base.id)
                elif isinstance(base, ast.Attribute):
                    bases.append(base.attr)
            signature = f"class {node.name}({', '.join(bases)})" if bases else f"class {node.name}"
            symbols.append(
                SymbolRecord(
                    name=node.name,
                    kind="class",
                    file=rel_path,
                    start_line=int(node.lineno),
                    end_line=_safe_end_lineno(node),
                    signature=signature,
                    docstring=ast.get_docstring(node) or "",
                    module=module,
                )
            )

    function_refs = _extract_function_refs(rel_path, module, tree, imports, local_functions)
    return symbols, routes, imports, function_refs
