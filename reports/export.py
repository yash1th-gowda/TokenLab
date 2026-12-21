"""CSV and JSON export for offline statistical experiments."""

import csv
import io
import json
import os
import tempfile
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path

from TokenLab.analysis.frequency import (
    character_frequency,
    digit_letter_distribution,
    positional_frequency,
)
from TokenLab.analysis.ngrams import repeated_ngrams
from TokenLab.cryptography.csprng import SYNTHETIC_TOKEN_PREFIX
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


def export_synthetic_token_batch(
    tokens: Sequence[str],
    metadata: dict[str, object],
    destination: str | Path,
) -> tuple[Path, Path]:
    """Export visibly marked fictional tokens and metadata without overwriting."""
    tokens = tuple(tokens)
    if not tokens:
        raise ValueError("tokens must not be empty")
    if any(not isinstance(token, str) for token in tokens):
        raise ValueError("every token must be a string")
    if len(set(tokens)) != len(tokens):
        raise ValueError("synthetic token batch must be unique")
    if any(not token.startswith(SYNTHETIC_TOKEN_PREFIX) for token in tokens):
        raise ValueError("every token must have the TL-SYNTH- marker")
    required_metadata = {
        "timestamp_utc",
        "alphabet",
        "token_length",
        "batch_size",
        "generation_method",
        "token_prefix",
        "classification",
    }
    missing_metadata = required_metadata - metadata.keys()
    if missing_metadata:
        raise ValueError(
            "missing generation metadata: "
            + ", ".join(sorted(missing_metadata))
        )
    alphabet = metadata["alphabet"]
    token_length = metadata["token_length"]
    if not isinstance(alphabet, str) or not alphabet:
        raise ValueError("metadata alphabet must be a non-empty string")
    if (
        isinstance(token_length, bool)
        or not isinstance(token_length, int)
        or token_length < 1
    ):
        raise ValueError("metadata token_length must be a positive integer")
    if len(set(alphabet)) != len(alphabet):
        raise ValueError("metadata alphabet must contain unique characters")
    if metadata["token_prefix"] != SYNTHETIC_TOKEN_PREFIX:
        raise ValueError("metadata token_prefix must match the synthetic marker")
    if metadata["classification"] != "SYNTHETIC - NOT A REDEMPTION CODE":
        raise ValueError("metadata classification must mark tokens as synthetic")
    timestamp_utc = metadata["timestamp_utc"]
    if not isinstance(timestamp_utc, str) or not timestamp_utc:
        raise ValueError("metadata timestamp_utc must be a non-empty string")
    try:
        parsed_timestamp = datetime.fromisoformat(timestamp_utc)
    except ValueError as error:
        raise ValueError("metadata timestamp_utc must be a valid ISO timestamp") from error
    if (
        parsed_timestamp.tzinfo is None
        or parsed_timestamp.utcoffset() is None
    ):
        raise ValueError("metadata timestamp_utc must be timezone-aware")
    if parsed_timestamp.utcoffset() != timedelta(0):
        raise ValueError("metadata timestamp_utc must use the UTC offset")
    normalized_metadata = dict(metadata)
    normalized_metadata["timestamp_utc"] = (
        parsed_timestamp.astimezone(timezone.utc).isoformat()
    )
    if (
        not isinstance(metadata["generation_method"], str)
        or not metadata["generation_method"]
    ):
        raise ValueError("metadata generation_method must be a non-empty string")
    if any(
        len(token[len(SYNTHETIC_TOKEN_PREFIX) :]) != token_length
        or set(token[len(SYNTHETIC_TOKEN_PREFIX) :]) - set(alphabet)
        for token in tokens
    ):
        raise ValueError("tokens do not match metadata token_length and alphabet")
    batch_size = metadata["batch_size"]
    if (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or batch_size != len(tokens)
    ):
        raise ValueError("metadata batch_size must match the token count")

    directory = Path(destination)
    document = {
        "classification": "SYNTHETIC - NOT A REDEMPTION CODE",
        "metadata": normalized_metadata,
        "tokens": list(tokens),
    }
    json_content = json.dumps(
        document,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    ) + "\n"
    csv_buffer = io.StringIO(newline="")
    writer = csv.writer(csv_buffer)
    writer.writerow(
        [
            "token",
            "classification",
            "timestamp_utc",
            "alphabet",
            "token_length",
            "batch_size",
            "generation_method",
            "metadata_json",
        ]
    )
    metadata_json = json.dumps(
        normalized_metadata,
        sort_keys=True,
        allow_nan=False,
    )
    writer.writerows(
        (
            token,
            normalized_metadata["classification"],
            normalized_metadata["timestamp_utc"],
            normalized_metadata["alphabet"],
            normalized_metadata["token_length"],
            normalized_metadata["batch_size"],
            normalized_metadata["generation_method"],
            metadata_json,
        )
        for token in tokens
    )
    csv_content = csv_buffer.getvalue()

    directory.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(directory):
        raise FileExistsError(
            f"batch report destination already exists: {directory}"
        )

    with tempfile.TemporaryDirectory(
        prefix=f".{directory.name}.staging-",
        dir=directory.parent,
    ) as staging_name:
        staging_directory = Path(staging_name)
        with (staging_directory / "synthetic_tokens.csv").open(
            "x",
            newline="",
            encoding="utf-8",
        ) as file:
            file.write(csv_content)
        with (staging_directory / "synthetic_tokens.json").open(
            "x",
            encoding="utf-8",
        ) as file:
            file.write(json_content)
        if os.path.lexists(directory):
            raise FileExistsError(
                f"batch report destination already exists: {directory}"
            )
        staging_directory.rename(directory)

    csv_path = directory / "synthetic_tokens.csv"
    json_path = directory / "synthetic_tokens.json"
    return csv_path, json_path
