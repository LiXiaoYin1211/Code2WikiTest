from __future__ import annotations

from pathlib import Path

BAD_REFERENCES = ["详见上文", "如上文", "见前文", "as mentioned above", "see above"]


def check_markdown_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    issues: list[str] = []
    if not text.strip().startswith("#"):
        issues.append("文档缺少一级标题")
    if "## Evidence" in text and "- `" not in text and "- " not in text:
        issues.append("Evidence 章节为空")
    for phrase in BAD_REFERENCES:
        if phrase.lower() in text.lower():
            issues.append(f"存在非自包含表达: {phrase}")
    if "Unknown" in text:
        issues.append("存在 Unknown，需要人工补充或接受不确定标记")
    score = max(0, 100 - len(issues) * 15)
    return {"path": path.as_posix(), "score": score, "issues": issues}


def run_quality_checks(output_dir: str | Path, required: list[str] | None = None) -> dict:
    root = Path(output_dir)
    docs = sorted(path for path in root.rglob("*.md") if path.is_file())
    results = [check_markdown_file(path) for path in docs]
    total_issues = sum(len(item["issues"]) for item in results)
    avg_score = round(sum(item["score"] for item in results) / len(results), 2) if results else 0
    required_docs = required or ["index.md", "repository_analysis.md", "api_reference.md"]
    missing = [name for name in required_docs if not (root / name).exists()]
    return {
        "passed": not missing and total_issues == 0,
        "average_score": avg_score,
        "documents_checked": len(results),
        "missing_required_documents": missing,
        "total_issues": total_issues + len(missing),
        "results": results,
    }
