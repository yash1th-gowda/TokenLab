"""CSV and JSON export for offline statistical experiments."""

import csv
import json
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from TokenLab.analysis.frequency import (
    character_frequency,
    digit_letter_distribution,
    positional_frequency,
)
from TokenLab.analysis.ngrams import repeated_ngrams
from TokenLab.reports.metadata import ReportMetadata


def export_statistical_csv(
    samples: Sequence[str],
    destination: str | Path,
    metadata: ReportMetadata,
    *,
    overwrite: bool = False,
) -> Path:
    """Export statistical data and shared provenance without implicit overwrite."""
    sample_list = list(samples)
    metadata.validate_samples(sample_list)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["metric", "position", "value", "count", "proportion"]
    total_characters = sum(map(len, sample_list))
    rows: list[dict[str, object]] = []

    for character, count in sorted(character_frequency(sample_list).items()):
        rows.append(
            {
                "metric": "character",
                "position": "",
                "value": character,
                "count": count,
                "proportion": count / total_characters if total_characters else 0,
            }
        )
    for position, counts in sorted(positional_frequency(sample_list).items()):
        total_at_position = sum(counts.values())
        for character, count in sorted(counts.items()):
            rows.append(
                {
                    "metric": "position",
                    "position": position + 1,
                    "value": character,
                    "count": count,
                    "proportion": count / total_at_position,
                }
            )
    for category, count in digit_letter_distribution(sample_list).items():
        rows.append(
            {
                "metric": "character_class",
                "position": "",
                "value": category,
                "count": count,
                "proportion": count / total_characters if total_characters else 0,
            }
        )

    bigram_counts = repeated_ngrams(sample_list, n=2)
    total_bigrams = sum(max(0, len(sample) - 1) for sample in sample_list)
    for bigram, count in sorted(bigram_counts.items()):
        rows.append(
            {
                "metric": "repeated_bigram",
                "position": "",
                "value": bigram,
                "count": count,
                "proportion": count / total_bigrams if total_bigrams else 0,
            }
        )

    for name, value in metadata.to_dict().items():
        rows.append(
            {
                "metric": "report_metadata",
                "position": "",
                "value": f"{name}={json.dumps(value, sort_keys=True)}",
                "count": "",
                "proportion": "",
            }
        )

    mode = "w" if overwrite else "x"
    with path.open(mode, newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def record_experiment(
    experiment: str,
    parameters: dict[str, object],
    results: dict[str, object],
    destination: str | Path,
    metadata: ReportMetadata,
    observed_at: datetime | None = None,
    *,
    overwrite: bool = False,
) -> Path:
    """Write experiment details and shared provenance as a JSON record."""
    timestamp = observed_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("observed_at must be timezone-aware")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    document = {
        "experiment": experiment,
        "observed_at_utc": timestamp.astimezone(timezone.utc).isoformat(),
        "metadata": metadata.to_dict(),
        "parameters": parameters,
        "results": results,
    }
    mode = "w" if overwrite else "x"
    with path.open(mode, encoding="utf-8") as file:
        json.dump(document, file, indent=2, sort_keys=True)
        file.write("\n")
    return path
