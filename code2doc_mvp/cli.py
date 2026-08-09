from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analyzer import analyze_to_docs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Code2Doc MVP for Python/FastAPI repositories")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser("analyze", help="Analyze a local repository and generate final LLM docs")
    analyze.add_argument("repo", help="Local repository path")
    analyze.add_argument("--output", "-o", required=True, help="Output directory")
    analyze.add_argument("--json", action="store_true", help="Print machine-readable JSON result")
    analyze.add_argument("--env-file", default=None, help="Optional .env file path")
    analyze.add_argument("--no-llm", action="store_true", help="Disable LLM and generate static fallback final docs")
    analyze.add_argument("--provider", default="deepseek", choices=["deepseek", "qwen", "none"], help="LLM provider, default: deepseek")

    # Backward-compatible advanced aliases. README intentionally documents the simpler options above.
    analyze.add_argument("--api-key", default=None, help=argparse.SUPPRESS)
    analyze.add_argument("--base-url", default=None, help=argparse.SUPPRESS)
    analyze.add_argument("--model", default=None, help=argparse.SUPPRESS)
    analyze.add_argument("--use-llm", action="store_true", help=argparse.SUPPRESS)
    analyze.add_argument("--llm-provider", default=None, choices=["none", "deepseek", "qwen"], help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        provider = args.llm_provider or args.provider
        use_llm = not args.no_llm
        if args.use_llm:
            use_llm = True
        result = analyze_to_docs(
            Path(args.repo),
            Path(args.output),
            use_llm=use_llm,
            llm_provider=provider,
            llm_api_key=args.api_key,
            llm_base_url=args.base_url,
            llm_model=args.model,
            env_file=Path(args.env_file) if args.env_file else None,
        )
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("Code2Doc analysis completed")
            print(f"Repository: {result['root']}")
            print(f"Output: {result['output_dir']}")
            print(f"Intermediate: {result['intermediate_dir']}")
            print(f"Final docs: {result['final_dir']}")
            print(f"Final doc: {result['final_doc']}")
            print(f"Files: {result['files']}, symbols: {result['symbols']}, routes: {result['routes']}")
            print(f"LLM requested: {result['llm']['requested']}, enabled: {result['llm']['enabled']}, status: {result['llm']['status']}")
            print(f"Quality passed: {result['quality']['passed']}, average score: {result['quality']['average_score']}")
        return 0

    parser.error("Unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
