from pathlib import Path

import pytest

from TokenLab.data.dataset import load_synthetic_dataset, load_token_dataset


def test_bundled_synthetic_dataset_is_seven_fixed_twelve_character_samples() -> None:
    dataset = load_synthetic_dataset()

    assert dataset.samples == (
        "7KQ2M9X4B6NP",
        "Q8L3T5V2C7RA",
        "4ZP6H1N8D3WK",
        "M2B7Y9F4J6QC",
        "9D3R5K8A1XVT",
        "H6W2P4C7Z9MN",
        "3VJ8Q1L5T2BK",
    )
    assert dataset.sample_count == 7
    assert dataset.sample_length == 12
    assert dataset.source.startswith("bundled synthetic")


def test_local_dataset_is_loaded_separately_and_reports_its_source(
    tmp_path: Path,
) -> None:
    source = tmp_path / "research.txt"
    source.write_text("# local research data\nAB12\nCD34\n", encoding="utf-8")

    dataset = load_token_dataset(source)

    assert dataset.samples == ("AB12", "CD34")
    assert dataset.sample_count == 2
    assert dataset.source == str(source.resolve())
    assert dataset.source != load_synthetic_dataset().source


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("AB12\nCD3\n", "inconsistent sample length"),
        ("AB12\nCD-4\n", "disallowed character"),
        ("# no records\n\n", "contains no samples"),
    ],
)
def test_local_dataset_rejects_invalid_records(
    tmp_path: Path,
    contents: str,
    message: str,
) -> None:
    source = tmp_path / "invalid.txt"
    source.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        load_token_dataset(source)


def test_missing_local_file_is_not_replaced_with_synthetic_data(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError):
        load_token_dataset(tmp_path / "missing.txt")
