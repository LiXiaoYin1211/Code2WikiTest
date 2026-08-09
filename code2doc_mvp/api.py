from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("FastAPI API requires: pip install -r requirements.txt") from exc

from .analyzer import analyze_to_docs

app = FastAPI(title="Code2Doc MVP", version="0.3.0")


class AnalyzeRequest(BaseModel):
    repo_path: str
    output_dir: str
    env_file: str | None = None
    no_llm: bool = False
    provider: str = "deepseek"

    # Backward-compatible advanced fields.
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/repos/analyze")
def analyze_repo(request: AnalyzeRequest) -> dict[str, Any]:
    repo = Path(request.repo_path).resolve()
    if not repo.exists() or not repo.is_dir():
        raise HTTPException(status_code=400, detail=f"Repository path does not exist: {repo}")
    try:
        return analyze_to_docs(
            repo,
            Path(request.output_dir),
            use_llm=not request.no_llm,
            llm_provider=request.provider,
            llm_api_key=request.api_key,
            llm_base_url=request.base_url,
            llm_model=request.model,
            env_file=Path(request.env_file) if request.env_file else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=str(exc)) from exc
