"""Position-specific entropy analysis for synthetic token samples."""

from collections.abc import Iterable

from TokenLab.analysis.entropy import shannon_entropy
from TokenLab.analysis.frequency import positional_frequency


def positional_entropy(samples: Iterable[str]) -> dict[int, float]:
    """Return observed Shannon entropy in bits for each zero-based position."""
    positions = positional_frequency(samples)
    return {
        position: shannon_entropy(counts.elements())
        for position, counts in positions.items()
    }
