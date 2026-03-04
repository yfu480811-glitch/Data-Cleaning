"""End-to-end pipeline orchestration for normalize + filter + dedup + quality."""

from __future__ import annotations

from typing import Any

from .adapters import DatasetAdapter
from .dedup import exact_dedup, near_dedup_minhash_lsh
from .export import export_clean_jsonl, export_sample_jsonl
from .filters import BasicFilterConfig, basic_filter
from .io import load_dataset_records, write_json, write_jsonl
from .normalize import normalize_record
from .plots import generate_stats_plots
from .quality import quality_filter, quality_score
from .stats import StatsTracker


def run_pipeline(config: dict[str, Any], max_samples_override: int | None = None) -> dict[str, Any]:
    """Run load -> adapt -> normalize -> basic_filter -> dedup -> quality_filter."""
    dataset_name = str(config.get("dataset_name", "")).strip()
    split = str(config.get("split", "train") or "train").strip() or "train"
    field_mapping = config.get("field_mapping", {}) or {}
    output_cfg = config.get("output", {}) or {}

    max_samples = max_samples_override
    if max_samples is None and config.get("max_samples") is not None:
        max_samples = int(config["max_samples"])

    dedup_cfg = config.get("dedup", {}) if isinstance(config.get("dedup"), dict) else {}
    dedup_threshold = float(dedup_cfg.get("threshold", 0.9))
    dedup_num_perm = int(dedup_cfg.get("num_perm", 128))
    dedup_shingle_size = int(dedup_cfg.get("shingle_size", 5))

    quality_threshold = float(config.get("quality_threshold", 0.5))

    normalized_path = output_cfg.get("normalized_path", "outputs/normalized.jsonl")
    clean_path = output_cfg.get("clean_path", "outputs/cleaned.jsonl")
    clean_export_dir = output_cfg.get("clean_export_dir", "outputs/clean")
    stats_path = output_cfg.get("stats_summary_path", "outputs/stats/summary.json")
    plots_dir = output_cfg.get("plots_dir", "outputs/stats/plots")
    sample_size = int(output_cfg.get("sample_size", 50))

    stats = StatsTracker()
    adapter = DatasetAdapter(field_mapping=field_mapping, source=dataset_name or "unknown")
    filter_cfg = BasicFilterConfig.from_yaml(config)

    dropped_records: list[dict[str, Any]] = []

    load_result = load_dataset_records(
        dataset_name=dataset_name,
        split=split,
        streaming=False,
        max_samples=max_samples,
    )

    for item in load_result.skipped:
        reason = str(item.get("reason", "unknown"))
        stats.record_drop(reason)
        dropped_records.append({"stage": "load", **item})

    raw_count = len(load_result.records)
    stats.record_stage("load", input_count=raw_count, output_count=raw_count)

    adapted_records: list[dict[str, Any]] = []
    for idx, raw in enumerate(load_result.records):
        adapted = adapter.adapt(raw, record_id=str(idx))
        if adapted.record is None:
            reason = str((adapted.error or {}).get("reason", "unknown"))
            stats.record_drop(reason)
            dropped_records.append({"stage": "adapt", **(adapted.error or {})})
            continue
        adapted_records.append(adapted.record)
    stats.record_stage("adapt", input_count=raw_count, output_count=len(adapted_records))

    normalized_records = [normalize_record(item) for item in adapted_records]
    for item in normalized_records:
        stats.record_lengths(item)
    stats.record_stage("normalize", input_count=len(adapted_records), output_count=len(normalized_records))
    write_jsonl(normalized_records, normalized_path)

    filtered_records: list[dict[str, Any]] = []
    for item in normalized_records:
        keep, reason = basic_filter(item, filter_cfg)
        if not keep:
            drop_reason = reason or "unknown"
            stats.record_drop(drop_reason)
            dropped_records.append({"stage": "basic_filter", "id": item.get("id", ""), "reason": drop_reason, "meta": {}})
            continue
        filtered_records.append(item)
    stats.record_stage(
        "basic_filter",
        input_count=len(normalized_records),
        output_count=len(filtered_records),
    )

    exact_result = exact_dedup(filtered_records)
    for item in exact_result.dropped:
        reason = str(item.get("reason", "unknown"))
        stats.record_drop(reason)
        dropped_records.append({"stage": "exact_dedup", **item})
    stats.record_stage(
        "exact_dedup",
        input_count=len(filtered_records),
        output_count=len(exact_result.kept),
    )

    near_result = near_dedup_minhash_lsh(
        exact_result.kept,
        threshold=dedup_threshold,
        num_perm=dedup_num_perm,
        shingle_size=dedup_shingle_size,
    )
    for item in near_result.dropped:
        reason = str(item.get("reason", "unknown"))
        stats.record_drop(reason)
        dropped_records.append({"stage": "near_dedup", **item})
    stats.record_stage(
        "near_dedup",
        input_count=len(exact_result.kept),
        output_count=len(near_result.kept),
    )

    quality_kept: list[dict[str, Any]] = []
    for item in near_result.kept:
        score = quality_score(item)
        item_with_score = dict(item)
        item_with_score["quality_score"] = score
        stats.record_quality_score(score)

        keep, reason = quality_filter(item_with_score, quality_threshold)
        if not keep:
            drop_reason = reason or "unknown"
            stats.record_drop(drop_reason)
            dropped_records.append(
                {
                    "stage": "quality_filter",
                    "id": item_with_score.get("id", ""),
                    "reason": drop_reason,
                    "meta": {"quality_score": score, "threshold": quality_threshold},
                }
            )
            continue
        quality_kept.append(item_with_score)

    stats.record_stage(
        "quality_filter",
        input_count=len(near_result.kept),
        output_count=len(quality_kept),
    )

    # Backward-compatible clean output.
    write_jsonl(quality_kept, clean_path)

    # Required export bundle.
    clean_jsonl_path = export_clean_jsonl(quality_kept, output_dir=clean_export_dir)
    sample_paths = export_sample_jsonl(
        kept_records=quality_kept,
        dropped_records=dropped_records,
        output_dir=clean_export_dir,
        sample_size=sample_size,
    )

    summary = stats.to_summary(
        raw_count=raw_count,
        after_basic_filter_count=len(filtered_records),
        after_dedup_count=len(near_result.kept),
        after_quality_filter_count=len(quality_kept),
    )
    summary["quality_threshold"] = quality_threshold
    summary["exports"] = {
        "normalized_path": str(normalized_path),
        "clean_path": str(clean_path),
        "clean_jsonl_path": clean_jsonl_path,
        **sample_paths,
        "stats_summary_path": str(stats_path),
    }

    try:
        plot_paths = generate_stats_plots(stats, output_dir=plots_dir)
        summary["plots"] = plot_paths
    except RuntimeError as exc:
        summary["plots"] = {"warning": str(exc)}

    write_json(summary, stats_path)

    _print_stage_logs(summary)
    return summary


def _print_stage_logs(summary: dict[str, Any]) -> None:
    stages = summary.get("stages", {})
    for stage_name, counts in stages.items():
        print(
            f"[stage] {stage_name}: "
            f"input={counts.get('input', 0)} output={counts.get('output', 0)} "
            f"dropped={counts.get('dropped', 0)} drop_rate={counts.get('drop_rate', 0.0)}"
        )

    overview = summary.get("overview", {})
    print(f"[summary] overview={overview}")
    print(f"[summary] drop_reasons={summary.get('drop_reasons', {})}")
    print(f"[summary] dedup={summary.get('dedup', {})}")
    print(f"[summary] quality={summary.get('quality', {})}")
    print(f"[summary] exports={summary.get('exports', {})}")
