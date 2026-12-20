"""Validated, explicitly sourced token datasets."""

import hashlib
import json
import string
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TOKEN_ALPHABET = string.ascii_uppercase + string.digits
_SYNTHETIC_DATASET_PATH = Path(__file__).with_name("sample_codes.txt")
_SYNTHETIC_DATASET_SOURCE = "bundled synthetic (TokenLab/data/sample_codes.txt)"


@dataclass(frozen=True)
class TokenDataset:
    """A validated dataset kept separate from other dataset sources."""

    samples: tuple[str, ...]
    source: str
    alphabet: str

    @property
    def sample_count(self) -> int:
        """Return the number of records in the dataset."""
        return len(self.samples)

    @property
    def sample_length(self) -> int:
        """Return the common record length for this validated dataset."""
        return len(self.samples[0])

    @property
    def content_digest(self) -> str:
        """Return the full SHA-256 digest of normalized samples and alphabet."""
        return dataset_content_digest(self.samples, self.alphabet)

    @property
    def provenance(self) -> "DatasetProvenance":
        """Return the shared provenance record for this dataset."""
        return DatasetProvenance(
            dataset_id=self.content_digest,
            source=self.source,
            sample_count=self.sample_count,
            alphabet=self.alphabet,
        )


@dataclass(frozen=True)
class DatasetProvenance:
    """Identity and origin metadata shared by all report formats."""

    dataset_id: str
    source: str
    sample_count: int
    alphabet: str


def dataset_content_digest(samples: tuple[str, ...], alphabet: str) -> str:
    """Return a full SHA-256 identity for normalized samples and alphabet."""
    payload = json.dumps(
        {"alphabet": alphabet, "samples": samples},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_token_dataset(
    path: str | Path,
    allowed_alphabet: str = DEFAULT_TOKEN_ALPHABET,
) -> TokenDataset:
    """Load one local dataset, rejecting mixed lengths and disallowed symbols.

    Blank lines and lines whose first non-whitespace character is ``#`` are
    treated as comments. Every other line is one complete sample.
    """
    if not allowed_alphabet or len(set(allowed_alphabet)) != len(allowed_alphabet):
        raise ValueError("allowed_alphabet must contain unique characters")

    file_path = Path(path).expanduser().resolve()
    text = file_path.read_text(encoding="utf-8")
    samples: list[str] = []
    sample_lines: list[int] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        sample = line.strip()
        if not sample or sample.startswith("#"):
            continue
        samples.append(sample)
        sample_lines.append(line_number)

    if not samples:
        raise ValueError(f"dataset contains no samples: {file_path}")

    expected_length = len(samples[0])
    for sample, line_number in zip(samples, sample_lines):
        if len(sample) != expected_length:
            raise ValueError(
                f"inconsistent sample length at {file_path}:{line_number}; "
                f"expected {expected_length}, got {len(sample)}"
            )
        invalid = sorted(set(sample) - set(allowed_alphabet))
        if invalid:
            raise ValueError(
                f"disallowed character(s) at {file_path}:{line_number}: "
                f"{''.join(invalid)!r}"
            )

    return TokenDataset(tuple(samples), str(file_path), allowed_alphabet)


def load_synthetic_dataset() -> TokenDataset:
    """Load only the seven bundled fictional samples, without merging data."""
    dataset = load_token_dataset(_SYNTHETIC_DATASET_PATH)
    return TokenDataset(
        dataset.samples,
        _SYNTHETIC_DATASET_SOURCE,
        dataset.alphabet,
    )
