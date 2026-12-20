"""Repeated n-gram analysis within synthetic token samples."""

from collections import Counter
from collections.abc import Iterable


def repeated_ngrams(
    samples: Iterable[str],
    n: int = 2,
    minimum_occurrences: int = 2,
) -> Counter[str]:
    """Count n-grams occurring at least the requested number of times."""
    if n < 1:
        raise ValueError("n must be a positive integer")
    if minimum_occurrences < 1:
        raise ValueError("minimum_occurrences must be positive")

    counts: Counter[str] = Counter()
    for sample in samples:
        counts.update(
            sample[index : index + n]
            for index in range(max(0, len(sample) - n + 1))
        )
    return Counter(
        {ngram: count for ngram, count in counts.items()
         if count >= minimum_occurrences}
    )
