#!/usr/bin/env python3
"""Generate a markdown report from pipeline summary + plot artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate markdown report for llm_data_cleaner outputs.")
    parser.add_argument("--summary", default="outputs/stats/summary.json", help="Path to summary.json")
    parser.add_argument("--plots-dir", default="outputs/stats/plots", help="Directory containing generated png plots")
    parser.add_argument("--output", default="outputs/stats/REPORT.md", help="Output markdown report path")
    parser.add_argument("--dataset-name", default="unknown", help="Optional dataset name shown in report")
    parser.add_argument("--split", default="unknown", help="Optional split shown in report")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summary_path = Path(args.summary)
    plots_dir = Path(args.plots_dir)
    output_path = Path(args.output)

    if not summary_path.exists():
        raise FileNotFoundError(f"summary file not found: {summary_path}")

    summary = _read_json(summary_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    report = _build_report(
        summary=summary,
        summary_path=summary_path,
        plots_dir=plots_dir,
        output_path=output_path,
        dataset_name=args.dataset_name,
        split=args.split,
    )

    output_path.write_text(report, encoding="utf-8")
    print(f"report generated: {output_path}")
    return 0


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("summary.json root must be an object")
    return data


def _build_report(
    summary: dict[str, Any],
    summary_path: Path,
    plots_dir: Path,
    output_path: Path,
    dataset_name: str,
    split: str,
) -> str:
    overview = summary.get("overview", {}) if isinstance(summary.get("overview"), dict) else {}
    stages = summary.get("stages", {}) if isinstance(summary.get("stages"), dict) else {}
    dedup = summary.get("dedup", {}) if isinstance(summary.get("dedup"), dict) else {}
    quality = summary.get("quality", {}) if isinstance(summary.get("quality"), dict) else {}
    drop_reasons = summary.get("drop_reasons", {}) if isinstance(summary.get("drop_reasons"), dict) else {}
    reason_map = drop_reasons.get("by_reason", {}) if isinstance(drop_reasons.get("by_reason"), dict) else {}

    top_reasons = sorted(reason_map.items(), key=lambda x: x[1], reverse=True)[:10]

    lines: list[str] = []
    lines.append("# Data Cleaning Report")
    lines.append("")
    lines.append("## Dataset Information")
    lines.append("")
    lines.append(f"- Dataset: `{dataset_name}`")
    lines.append(f"- Split: `{split}`")
    lines.append(f"- Summary Source: `{_rel(summary_path, output_path.parent)}`")
    lines.append("")

    lines.append("## Pipeline Steps")
    lines.append("")
    lines.append("| Stage | Input | Output | Dropped | Drop Rate |")
    lines.append("|---|---:|---:|---:|---:|")
    for stage_name, stats in stages.items():
        if not isinstance(stats, dict):
            continue
        lines.append(
            "| "
            + f"{stage_name} | {stats.get('input', 0)} | {stats.get('output', 0)} | "
            + f"{stats.get('dropped', 0)} | {stats.get('drop_rate', 0.0)} |"
        )
    lines.append("")

    lines.append("## Key Metrics")
    lines.append("")
    lines.append(f"- Raw Count: **{overview.get('raw_count', 0)}**")
    lines.append(f"- After Basic Filter: **{overview.get('after_basic_filter_count', 0)}**")
    lines.append(f"- After Dedup: **{overview.get('after_dedup_count', 0)}**")
    lines.append(f"- After Quality Filter: **{overview.get('after_quality_filter_count', 0)}**")
    lines.append(f"- Dedup Drop Rate: **{dedup.get('drop_rate', 0.0)}**")
    lines.append(f"- Quality Mean / P50 / P90: **{quality.get('mean', 0.0)} / {quality.get('p50', 0.0)} / {quality.get('p90', 0.0)}**")
    lines.append("")

    lines.append("## Top Drop Reasons")
    lines.append("")
    if top_reasons:
        lines.append("| Reason | Count |")
        lines.append("|---|---:|")
        for reason, cnt in top_reasons:
            lines.append(f"| {reason} | {cnt} |")
    else:
        lines.append("- No drop reasons available.")
    lines.append("")

    lines.append("## Plots")
    lines.append("")
    plot_paths = sorted(plots_dir.glob("*.png")) if plots_dir.exists() else []
    if plot_paths:
        for png in plot_paths:
            rel = _rel(png, output_path.parent)
            lines.append(f"### {png.stem}")
            lines.append("")
            lines.append(f"![{png.stem}]({rel})")
            lines.append("")
    else:
        lines.append(f"- No png files found in `{_rel(plots_dir, output_path.parent)}`")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _rel(path: Path, base: Path) -> str:
    try:
        return str(path.resolve().relative_to(base.resolve()))
    except Exception:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
