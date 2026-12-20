"""Shannon entropy calculations for observed symbol sequences."""

import math
from collections import Counter
from collections.abc import Hashable, Iterable


def shannon_entropy(values: Iterable[Hashable]) -> float:
    """Return observed Shannon entropy in bits; empty input has zero entropy."""
    counts = Counter(values)
    total = sum(counts.values())
    if total == 0:
        return 0.0
    return -sum(
        (count / total) * math.log2(count / total)
        for count in counts.values()
    )
