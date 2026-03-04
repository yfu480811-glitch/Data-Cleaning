"""CLI for running the cleaning pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI parser."""
    parser = argparse.ArgumentParser(
        prog="llm_data_cleaner",
        description="LLM dataset cleaning toolkit.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run full cleaning pipeline (normalize/filter/dedup/quality/export).")
    run_parser.add_argument("--config", default="configs/default.yaml", help="Path to YAML config.")
    run_parser.add_argument("--max-samples", type=int, default=None, help="Override max sample count.")
    return parser


def run_from_args(args: argparse.Namespace) -> int:
    """Execute subcommands from parsed arguments."""
    if args.command != "run":
        return 1

    config = _load_yaml(args.config)
    summary = run_pipeline(config=config, max_samples_override=args.max_samples)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _load_yaml(path: str | Path) -> dict[str, Any]:
    import yaml

    with Path(path).open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError("Config root must be a mapping/object")
    return data
