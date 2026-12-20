"""Frequency summaries for synthetic token samples."""

from collections import Counter
from collections.abc import Iterable


def character_frequency(samples: Iterable[str]) -> Counter[str]:
    """Count every character across all supplied samples."""
    counts: Counter[str] = Counter()
    for sample in samples:
        counts.update(sample)
    return counts


def positional_frequency(samples: Iterable[str]) -> dict[int, Counter[str]]:
    """Count characters at each zero-based position across samples."""
    positions: dict[int, Counter[str]] = {}
    for sample in samples:
        for index, character in enumerate(sample):
            positions.setdefault(index, Counter())[character] += 1
    return positions


def digit_letter_distribution(samples: Iterable[str]) -> dict[str, int]:
    """Count digits, letters, and other characters across all samples."""
    distribution = {"digits": 0, "letters": 0, "other": 0}
    for sample in samples:
        for character in sample:
            if character.isdigit():
                distribution["digits"] += 1
            elif character.isalpha():
                distribution["letters"] += 1
            else:
                distribution["other"] += 1
    return distribution
