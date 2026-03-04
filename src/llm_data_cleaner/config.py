"""Configuration models and loading helpers.

TODO:
- Validate schema ranges and required fields.
- Support environment variable overrides.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CleanerConfig:
    """Container for runtime configuration values.

    Attributes:
        dataset_name: Dataset identifier (e.g., Hugging Face name/path).
        split: Dataset split to read from.
        field_mapping: Mapping from canonical fields to dataset columns.
        thresholds: Filtering thresholds for quality controls.
        dedup_threshold: Similarity threshold used by deduplication.
        output: Output destinations for cleaned data and reports.
        max_samples: Optional upper bound on processed samples.
    """

    dataset_name: str
    split: str
    field_mapping: dict[str, str]
    thresholds: dict[str, float | int]
    dedup_threshold: float
    output: dict[str, str]
    max_samples: int


def load_config(path: str | Path) -> CleanerConfig:
    """Load YAML configuration from disk.

    TODO:
    - Parse YAML and map values into ``CleanerConfig``.
    - Surface clear validation errors.

    Args:
        path: Path to a YAML configuration file.

    Returns:
        Parsed ``CleanerConfig`` object.
    """
    raise NotImplementedError("TODO: implement config loading")


def config_to_dict(config: CleanerConfig) -> dict[str, Any]:
    """Convert a config object into a serializable dictionary.

    TODO:
    - Normalize nested values for logging/reporting.

    Args:
        config: Runtime config object.

    Returns:
        Plain dictionary representation.
    """
    raise NotImplementedError("TODO: implement config serialization")
