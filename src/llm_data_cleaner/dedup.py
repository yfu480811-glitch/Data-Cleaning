"""Exact and near-duplicate removal utilities."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any


@dataclass
class DedupResult:
    """Result of one dedup stage."""

    kept: list[dict[str, Any]]
    dropped: list[dict[str, Any]]


def exact_dedup(records: list[dict[str, Any]]) -> DedupResult:
    """Deduplicate by SHA1 hash of normalized prompt+response text.

    Duplicates are dropped with reason ``exact_duplicate`` and first seen item is kept.
    """
    seen: set[str] = set()
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []

    for record in records:
        fingerprint = _sha1_text(_canonical_text(record))
        if fingerprint in seen:
            dropped.append(
                {
                    "id": str(record.get("id", "")),
                    "reason": "exact_duplicate",
                    "meta": {"fingerprint": fingerprint},
                }
            )
            continue
        seen.add(fingerprint)
        kept.append(record)

    return DedupResult(kept=kept, dropped=dropped)


def near_dedup_minhash_lsh(
    records: list[dict[str, Any]],
    threshold: float,
    num_perm: int,
    shingle_size: int,
) -> DedupResult:
    """Near-duplicate removal using MinHash + LSH with character n-grams.

    Uses datasketch ``MinHash`` and ``MinHashLSH`` to avoid O(n^2) comparisons.
    Keeps first item in each near-duplicate group and drops later hits with
    reason ``near_duplicate``.
    """
    try:
        from datasketch import MinHash, MinHashLSH
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            "datasketch is required for near_dedup_minhash_lsh; install datasketch>=1.6"
        ) from exc

    lsh = MinHashLSH(threshold=float(threshold), num_perm=int(num_perm))
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []

    for idx, record in enumerate(records):
        key = f"r{idx}"
        text = _canonical_text(record)
        mh = MinHash(num_perm=int(num_perm))
        for sh in _char_ngrams(text, int(shingle_size)):
            mh.update(sh.encode("utf-8"))

        # Query before insert, so first occurrence is kept.
        candidates = lsh.query(mh)
        if candidates:
            dropped.append(
                {
                    "id": str(record.get("id", "")),
                    "reason": "near_duplicate",
                    "meta": {"matched": candidates[0]},
                }
            )
            continue

        lsh.insert(key, mh)
        kept.append(record)

    return DedupResult(kept=kept, dropped=dropped)


def _canonical_text(record: dict[str, Any]) -> str:
    prompt = _normalize_text(str(record.get("prompt", "")))
    response = _normalize_text(str(record.get("response", "")))
    return f"{prompt}\n{response}".strip()


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return " ".join(text.split()).strip()


def _sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _char_ngrams(text: str, n: int) -> list[str]:
    compact = text.strip()
    n = max(1, int(n))
    if not compact:
        return [""]
    if len(compact) <= n:
        return [compact]
    return [compact[i : i + n] for i in range(0, len(compact) - n + 1)]
