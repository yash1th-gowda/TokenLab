"""Reproducible Monte Carlo comparison against a uniform-character null."""

import math
import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from TokenLab.data.dataset import dataset_content_digest

NULL_HYPOTHESIS = (
    "Every character is independently and uniformly drawn from the supplied "
    "alphabet; observed sample lengths are fixed."
)
ANALYSIS_LIMITATIONS = (
    "This exploratory test considers only pooled maximum character frequency; "
    "it ignores positional structure and cannot establish cryptographic "
    "unpredictability or production security. No multiple-testing adjustment "
    "is applied."
)
SIGNIFICANCE_THRESHOLD = 0.05


@dataclass(frozen=True)
class MonteCarloResult:
    """Summary of a maximum-frequency Monte Carlo comparison."""

    observed_max_frequency: int
    exceedances: int
    iterations: int
    empirical_exceedance_rate: float
    p_value: float
    standard_error: float | None
    confidence_interval: tuple[float, float]
    seed: int
    significance_threshold: float = SIGNIFICANCE_THRESHOLD
    dataset_id: str | None = None

    @property
    def statistically_significant(self) -> bool:
        """Whether the corrected Monte Carlo p-value is below alpha."""
        return self.p_value < self.significance_threshold

    @property
    def evidence_summary(self) -> str:
        """Describe the result without treating non-significance as proof."""
        lower, upper = self.confidence_interval
        if lower <= self.significance_threshold <= upper:
            return (
                "Inconclusive at the available simulation resolution: the "
                "95% Wilson interval overlaps the significance threshold; "
                "exploratory only."
            )
        if self.statistically_significant:
            return (
                "Nominally statistically significant against this null at "
                f"alpha={self.significance_threshold:.2f}; exploratory only."
            )
        return (
            "Not statistically significant against this null at "
            f"alpha={self.significance_threshold:.2f}; this does not establish "
            "that the null is true."
        )


def _wilson_interval(successes: int, trials: int) -> tuple[float, float]:
    """Return a two-sided 95% Wilson score interval for a binomial rate."""
    rate = successes / trials
    z = 1.959963984540054
    denominator = 1 + z * z / trials
    center = (rate + z * z / (2 * trials)) / denominator
    margin = (
        z
        * math.sqrt(
            rate * (1 - rate) / trials + z * z / (4 * trials * trials)
        )
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def monte_carlo_max_frequency(
    samples: Sequence[str],
    alphabet: str,
    iterations: int = 100_000,
    seed: int = 42,
) -> MonteCarloResult:
    """Compare pooled maximum frequency with a specified uniform null.

    Under the null hypothesis, all characters are independent and uniformly
    distributed over ``alphabet``. Each simulated record retains its observed
    length. The one-sided Monte Carlo p-value uses the add-one correction.
    Uncertainty is summarized by a 95% Wilson interval for the raw simulated
    exceedance rate and an approximate standard error for the corrected estimate.
    The standard error is unavailable when every iteration exceeds the observed
    statistic; the Wilson interval remains available in that boundary case.
    """
    samples = tuple(samples)
    if not samples or not any(samples):
        raise ValueError("samples must contain at least one character")
    if not alphabet or len(set(alphabet)) != len(alphabet):
        raise ValueError("alphabet must contain unique characters")
    if iterations < 1:
        raise ValueError("iterations must be positive")
    if not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if any(character not in alphabet for sample in samples for character in sample):
        raise ValueError("all sample characters must be present in alphabet")

    observed_max = max(Counter("".join(samples)).values())
    generator = random.Random(seed)
    exceedances = 0

    for _ in range(iterations):
        simulated_counts: Counter[str] = Counter()
        for sample in samples:
            simulated_counts.update(
                generator.choices(alphabet, k=len(sample))
            )
        if max(simulated_counts.values(), default=0) >= observed_max:
            exceedances += 1

    empirical_rate = exceedances / iterations
    p_value = (exceedances + 1) / (iterations + 1)
    return MonteCarloResult(
        observed_max_frequency=observed_max,
        exceedances=exceedances,
        iterations=iterations,
        empirical_exceedance_rate=empirical_rate,
        p_value=p_value,
        standard_error=(
            None
            if exceedances == iterations
            else math.sqrt(p_value * (1 - p_value) / (iterations + 1))
        ),
        confidence_interval=_wilson_interval(exceedances, iterations),
        seed=seed,
        dataset_id=dataset_content_digest(samples, alphabet),
    )
