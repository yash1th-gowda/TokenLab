import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image

from TokenLab.analysis.monte_carlo import MonteCarloResult, monte_carlo_max_frequency
from TokenLab.data.dataset import TokenDataset
from TokenLab.reports.charts import export_character_frequency_chart
from TokenLab.reports.export import (
    export_statistical_csv,
    export_synthetic_token_batch,
    record_experiment,
)
from TokenLab.reports.metadata import ReportMetadata
from TokenLab.reports.storage import resolve_report_directory
from TokenLab.reports.terminal import render_statistical_report


def _metadata(
    samples: list[str],
    source: str = "local research.txt",
    result: MonteCarloResult | None = None,
    alphabet: str | None = None,
) -> ReportMetadata:
    alphabet = alphabet or "".join(sorted(set("".join(samples))))
    dataset = TokenDataset(tuple(samples), source, alphabet)
    return ReportMetadata(dataset.provenance, result)


def test_terminal_report_includes_statistics_and_shared_provenance() -> None:
    samples = ["A1A", "A2A"]
    metadata = _metadata(samples, "local research.txt")
    result = monte_carlo_max_frequency(
        samples,
        metadata.dataset.alphabet,
        10,
        seed=5,
    )
    metadata = ReportMetadata(metadata.dataset, result)

    report = render_statistical_report(samples, metadata)

    assert "Dataset source: local research.txt" in report
    assert f"Dataset identity (SHA-256): {metadata.dataset.dataset_id}" in report
    assert "Dataset alphabet: 12A" in report
    assert "Sample count: 2" in report
    assert "POSITIONAL FREQUENCY AND ENTROPY" in report
    assert "DIGIT / LETTER DISTRIBUTION" in report
    assert "Add-one Monte Carlo p-value" in report
    assert "95% Wilson interval" in report
    assert "Random seed: 5" in report
    assert "Iterations: 10" in report
    assert "Assumptions:" in report
    assert "Limitations:" in report


def test_terminal_report_handles_all_exceedances_without_zero_standard_error() -> None:
    samples = ["A"]
    result = monte_carlo_max_frequency(samples, "AB", 8, seed=2)

    report = render_statistical_report(
        samples,
        _metadata(samples, result=result, alphabet="AB"),
    )

    assert "Add-one Monte Carlo p-value: 1.000000" in report
    assert "standard error: unavailable at all-exceedance boundary" in report
    assert "95% Wilson interval" in report


def test_csv_export_contains_statistics_and_full_metadata(tmp_path) -> None:
    samples = ["A1", "B2"]
    metadata = _metadata(samples, "test-research.txt")
    metadata = ReportMetadata(
        metadata.dataset,
        monte_carlo_max_frequency(
            samples,
            metadata.dataset.alphabet,
            10,
            seed=8,
        ),
    )
    destination = tmp_path / "nested" / "analysis.csv"

    result = export_statistical_csv(samples, destination, metadata)

    assert result == destination
    with destination.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert any(
        row["metric"] == "character" and row["value"] == "A" and row["count"] == "1"
        for row in rows
    )
    assert any(row["metric"] == "position" and row["position"] == "2" for row in rows)
    csv_metadata = {
        row["value"].split("=", 1)[0]: json.loads(row["value"].split("=", 1)[1])
        for row in rows
        if row["metric"] == "report_metadata"
    }
    expected_metadata = json.loads(json.dumps(metadata.to_dict()))
    assert csv_metadata == expected_metadata
    assert csv_metadata["dataset"]["sample_count"] == 2
    assert csv_metadata["dataset"]["dataset_id"] == metadata.dataset.dataset_id
    assert csv_metadata["monte_carlo"]["seed"] == 8
    assert csv_metadata["monte_carlo"]["iterations"] == 10
    assert csv_metadata["monte_carlo"]["p_value"] is not None
    assert csv_metadata["monte_carlo"]["confidence_interval"] is not None
    assert csv_metadata["assumptions"]
    assert csv_metadata["limitations"]


def test_experiment_record_persists_parameters_results_and_metadata(tmp_path) -> None:
    samples = ["A1", "B2"]
    metadata = _metadata(samples, "local-research.txt")
    metadata = ReportMetadata(
        metadata.dataset,
        monte_carlo_max_frequency(
            samples,
            metadata.dataset.alphabet,
            10,
            seed=3,
        ),
    )
    destination = tmp_path / "experiment.json"
    observed_at = datetime(2030, 1, 1, tzinfo=timezone.utc)

    record_experiment(
        "synthetic-frequency",
        {"sample_count": 2},
        {"max_count": 3},
        destination,
        metadata,
        observed_at,
    )

    stored = json.loads(destination.read_text(encoding="utf-8"))
    assert stored["parameters"] == {"sample_count": 2}
    assert stored["results"] == {"max_count": 3}
    assert stored["observed_at_utc"] == observed_at.isoformat()
    assert stored["metadata"] == metadata.to_dict()


def test_chart_export_embeds_the_shared_metadata(tmp_path) -> None:
    samples = ["AABB", "ABBA"]
    metadata = _metadata(samples, "chart-test.txt")
    metadata = ReportMetadata(
        metadata.dataset,
        monte_carlo_max_frequency(
            samples,
            metadata.dataset.alphabet,
            10,
            seed=6,
        ),
    )
    destination = export_character_frequency_chart(
        samples,
        tmp_path / "chart.png",
        metadata,
    )

    assert destination.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(destination) as image:
        embedded_metadata = json.loads(image.info["Description"])
    assert embedded_metadata == json.loads(json.dumps(metadata.to_dict()))


def test_reports_reject_samples_that_do_not_match_provenance(tmp_path) -> None:
    samples = ["A1", "B2"]
    metadata = _metadata(samples)

    with pytest.raises(ValueError, match="dataset identity"):
        export_statistical_csv(["A1", "B3"], tmp_path / "wrong.csv", metadata)
    with pytest.raises(ValueError, match="dataset identity"):
        export_character_frequency_chart(
            ["A1", "B3"],
            tmp_path / "wrong.png",
            metadata,
        )
    with pytest.raises(ValueError, match="dataset identity"):
        render_statistical_report(["A1", "B3"], metadata)


def test_direct_report_writers_refuse_existing_files_by_default(tmp_path) -> None:
    samples = ["A1", "B2"]
    metadata = _metadata(samples)
    metadata = ReportMetadata(
        metadata.dataset,
        monte_carlo_max_frequency(samples, metadata.dataset.alphabet, 4),
    )
    destinations = [
        tmp_path / "existing.csv",
        tmp_path / "existing.json",
        tmp_path / "existing.png",
    ]
    for destination in destinations:
        destination.write_bytes(b"keep this report")

    with pytest.raises(FileExistsError):
        export_statistical_csv(samples, destinations[0], metadata)
    with pytest.raises(FileExistsError):
        record_experiment("test", {}, {}, destinations[1], metadata)
    with pytest.raises(FileExistsError):
        export_character_frequency_chart(samples, destinations[2], metadata)

    assert [path.read_bytes() for path in destinations] == [
        b"keep this report",
        b"keep this report",
        b"keep this report",
    ]


def test_direct_report_writers_allow_explicit_overwrite(tmp_path) -> None:
    samples = ["A1", "B2"]
    metadata = _metadata(samples)
    destinations = [
        tmp_path / "overwrite.csv",
        tmp_path / "overwrite.json",
        tmp_path / "overwrite.png",
    ]
    for destination in destinations:
        destination.write_bytes(b"old")

    export_statistical_csv(samples, destinations[0], metadata, overwrite=True)
    record_experiment("test", {}, {}, destinations[1], metadata, overwrite=True)
    export_character_frequency_chart(
        samples,
        destinations[2],
        metadata,
        overwrite=True,
    )

    assert destinations[0].read_text(encoding="utf-8").startswith("metric,")
    stored = json.loads(destinations[1].read_text(encoding="utf-8"))
    assert stored["experiment"] == "test"
    assert stored["metadata"]["monte_carlo"]["status"] == "not_run"
    assert destinations[2].read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_synthetic_batch_exports_csv_and_json_without_overwriting(tmp_path) -> None:
    from TokenLab.cryptography.csprng import generate_synthetic_token_batch

    tokens = generate_synthetic_token_batch(count=5, length=8, alphabet="ABCD")
    metadata: dict[str, object] = {
        "timestamp_utc": "2030-01-01T00:00:00+00:00",
        "alphabet": "ABCD",
        "token_length": 8,
        "batch_size": 5,
        "generation_method": "Python secrets.choice (system CSPRNG)",
        "token_prefix": "TL-SYNTH-",
        "classification": "SYNTHETIC - NOT A REDEMPTION CODE",
    }
    output_directory = tmp_path / "batch"

    csv_path, json_path = export_synthetic_token_batch(
        tokens,
        metadata,
        output_directory,
    )

    with csv_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [row["token"] for row in rows] == list(tokens)
    assert all(row["classification"] == metadata["classification"] for row in rows)
    stored = json.loads(json_path.read_text(encoding="utf-8"))
    assert stored["tokens"] == list(tokens)
    assert stored["metadata"] == metadata
    assert stored["classification"] == metadata["classification"]
    csv_metadata = json.loads(rows[0]["metadata_json"])
    assert csv_metadata == stored["metadata"]
    assert all(
        row["timestamp_utc"] == stored["metadata"]["timestamp_utc"]
        and row["alphabet"] == stored["metadata"]["alphabet"]
        and row["token_length"] == str(stored["metadata"]["token_length"])
        and row["batch_size"] == str(stored["metadata"]["batch_size"])
        and row["generation_method"] == stored["metadata"]["generation_method"]
        for row in rows
    )

    with pytest.raises(FileExistsError):
        export_synthetic_token_batch(tokens, metadata, output_directory)
    assert json.loads(json_path.read_text(encoding="utf-8")) == stored


def _valid_synthetic_batch_metadata() -> dict[str, object]:
    return {
        "timestamp_utc": "2030-01-01T00:00:00+00:00",
        "alphabet": "AB",
        "token_length": 2,
        "batch_size": 2,
        "generation_method": "Python secrets.choice (system CSPRNG)",
        "token_prefix": "TL-SYNTH-",
        "classification": "SYNTHETIC - NOT A REDEMPTION CODE",
    }


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        ("2030-01-01T00:00:00+00:00", "2030-01-01T00:00:00+00:00"),
        ("2030-01-01T00:00:00Z", "2030-01-01T00:00:00+00:00"),
    ],
)
def test_synthetic_batch_export_normalizes_valid_utc_timestamp(
    tmp_path, timestamp: str, expected: str
) -> None:
    metadata = _valid_synthetic_batch_metadata()
    metadata["timestamp_utc"] = timestamp

    _, json_path = export_synthetic_token_batch(
        ("TL-SYNTH-AA", "TL-SYNTH-BB"),
        metadata,
        tmp_path / "utc-run",
    )

    assert json.loads(json_path.read_text(encoding="utf-8"))["metadata"][
        "timestamp_utc"
    ] == expected


@pytest.mark.parametrize(
    "timestamp",
    ["", "not-a-timestamp", "2030-01-01T00:00:00", "2030-01-01T00:00:00+02:00"],
)
def test_synthetic_batch_export_rejects_invalid_utc_timestamps(
    tmp_path, timestamp: str
) -> None:
    metadata = _valid_synthetic_batch_metadata()
    metadata["timestamp_utc"] = timestamp

    with pytest.raises(ValueError, match="timestamp_utc"):
        export_synthetic_token_batch(
            ("TL-SYNTH-AA", "TL-SYNTH-BB"),
            metadata,
            tmp_path / "invalid-time",
        )

    assert not (tmp_path / "invalid-time").exists()


@pytest.mark.parametrize(
    ("failed_filename", "message"),
    [
        ("synthetic_tokens.csv", "injected CSV write failure"),
        ("synthetic_tokens.json", "injected JSON write failure"),
    ],
)
def test_synthetic_batch_export_cleans_staging_after_write_failure(
    monkeypatch,
    tmp_path,
    failed_filename: str,
    message: str,
) -> None:
    tokens = ("TL-SYNTH-AA", "TL-SYNTH-BB")
    destination = tmp_path / "reports" / "run-test"
    original_open = Path.open

    class FailingFile:
        def __init__(self, file) -> None:
            self.file = file

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback) -> None:
            self.file.close()

        def write(self, content: str) -> int:
            self.file.write(content[:1])
            raise OSError(message)

    def failing_open(path, mode="r", *args, **kwargs):
        if path.name == failed_filename and mode == "x":
            return FailingFile(original_open(path, mode, *args, **kwargs))
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)

    with pytest.raises(OSError, match=message):
        export_synthetic_token_batch(
            tokens,
            _valid_synthetic_batch_metadata(),
            destination,
        )

    assert not destination.exists()
    assert list(destination.parent.iterdir()) == []


def test_synthetic_batch_export_rejects_non_json_metadata_before_writing(
    tmp_path,
) -> None:
    tokens = ("TL-SYNTH-AA", "TL-SYNTH-BB")
    metadata = _valid_synthetic_batch_metadata()
    metadata["unexpected"] = object()
    destination = tmp_path / "reports" / "run-test"

    with pytest.raises(TypeError):
        export_synthetic_token_batch(tokens, metadata, destination)

    assert not destination.parent.exists()


def test_synthetic_batch_export_preserves_existing_run_on_collision(
    tmp_path,
) -> None:
    tokens = ("TL-SYNTH-AA", "TL-SYNTH-BB")
    destination = tmp_path / "reports" / "run-existing"
    destination.mkdir(parents=True)
    csv_path = destination / "synthetic_tokens.csv"
    json_path = destination / "synthetic_tokens.json"
    csv_path.write_text("historical csv\n", encoding="utf-8")
    json_path.write_text("historical json\n", encoding="utf-8")

    with pytest.raises(FileExistsError):
        export_synthetic_token_batch(
            tokens,
            _valid_synthetic_batch_metadata(),
            destination,
        )

    assert csv_path.read_text(encoding="utf-8") == "historical csv\n"
    assert json_path.read_text(encoding="utf-8") == "historical json\n"
    assert list(destination.parent.iterdir()) == [destination]


@pytest.mark.parametrize(
    ("tokens", "metadata", "message"),
    [
        ((), {}, "must not be empty"),
        (("TL-SYNTH-AA", "TL-SYNTH-AA"), {}, "must be unique"),
        (("EXTERNAL-LIKE",), {}, "TL-SYNTH"),
        (
            ("TL-SYNTH-AA",),
            {"batch_size": 2},
            "missing generation metadata",
        ),
    ],
)
def test_synthetic_batch_export_rejects_invalid_input(
    tmp_path,
    tokens: tuple[str, ...],
    metadata: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        export_synthetic_token_batch(tokens, metadata, tmp_path / "batch")


def test_report_storage_uses_writable_platform_location_and_override(
    monkeypatch, tmp_path
) -> None:
    from TokenLab.reports import storage
    import TokenLab.main as package_main

    monkeypatch.setattr(storage.os, "name", "nt")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-app-data"))
    monkeypatch.setenv(storage.REPORT_DIRECTORY_ENV, str(tmp_path / "env-reports"))

    default = resolve_report_directory()
    override = resolve_report_directory(tmp_path / "custom-reports")
    installed_package = Path(package_main.__file__).resolve().parent

    assert default == tmp_path / "env-reports"
    assert override == tmp_path / "custom-reports"
    monkeypatch.delenv(storage.REPORT_DIRECTORY_ENV)
    platform_default = resolve_report_directory()
    assert platform_default == tmp_path / "local-app-data" / "TokenLab" / "reports"
    assert not platform_default.is_relative_to(installed_package)
