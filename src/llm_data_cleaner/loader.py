"""Dataset loading abstractions.

TODO:
- Integrate with ``datasets.load_dataset``.
- Add streaming mode for large corpora.
"""

from collections.abc import Iterable
from typing import Any

from .config import CleanerConfig


Record = dict[str, Any]


def load_raw_records(config: CleanerConfig) -> Iterable[Record]:
    """Load raw records from a configured dataset source.

    TODO:
    - Fetch dataset split.
    - Respect ``max_samples`` constraints.

    Args:
        config: Runtime cleaner configuration.

    Returns:
        Iterable of raw sample dictionaries.
    """
    raise NotImplementedError("TODO: implement dataset loading")


def map_fields(record: Record, mapping: dict[str, str]) -> Record:
    """Map source dataset keys to canonical field names.

    TODO:
    - Handle missing keys robustly.
    - Optionally preserve original payload.

    Args:
        record: Raw dataset row.
        mapping: Canonical-to-source field map.

    Returns:
        Canonicalized record.
    """
    raise NotImplementedError("TODO: implement field mapping")
