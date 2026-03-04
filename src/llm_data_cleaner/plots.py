"""Plot generation for pipeline statistics."""

from __future__ import annotations

from pathlib import Path

from .stats import StatsTracker


def generate_stats_plots(stats: StatsTracker, output_dir: str | Path = "outputs/stats/plots", top_n: int = 10) -> dict[str, str]:
    """Generate histogram/bar plots and return generated file paths."""
    try:
        import matplotlib.pyplot as plt
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("matplotlib is required for plot generation") from exc

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    paths: dict[str, str] = {}

    # 1) Prompt/response length distribution.
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].hist(stats.lengths.get("prompt", []), bins=40, color="#4C72B0", alpha=0.8)
    axes[0].set_title("Prompt Length Distribution")
    axes[0].set_xlabel("Length")
    axes[0].set_ylabel("Count")

    axes[1].hist(stats.lengths.get("response", []), bins=40, color="#55A868", alpha=0.8)
    axes[1].set_title("Response Length Distribution")
    axes[1].set_xlabel("Length")
    axes[1].set_ylabel("Count")

    fig.tight_layout()
    length_path = out / "length_distribution.png"
    fig.savefig(length_path, dpi=160)
    plt.close(fig)
    paths["length_distribution"] = str(length_path)

    # 2) Drop reason Top-N bar chart.
    items = sorted(stats.reason_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
    fig, ax = plt.subplots(figsize=(9, 4))
    labels = [k for k, _ in items]
    values = [v for _, v in items]
    ax.bar(labels, values, color="#C44E52", alpha=0.85)
    ax.set_title(f"Drop Reasons Top {top_n}")
    ax.set_ylabel("Count")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    reasons_path = out / "drop_reasons_topn.png"
    fig.savefig(reasons_path, dpi=160)
    plt.close(fig)
    paths["drop_reasons_topn"] = str(reasons_path)

    # 3) Quality score histogram.
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(stats.quality_scores, bins=20, range=(0.0, 1.0), color="#8172B3", alpha=0.85)
    ax.set_title("Quality Score Distribution")
    ax.set_xlabel("Score")
    ax.set_ylabel("Count")
    fig.tight_layout()
    quality_path = out / "quality_score_distribution.png"
    fig.savefig(quality_path, dpi=160)
    plt.close(fig)
    paths["quality_score_distribution"] = str(quality_path)

    return paths
