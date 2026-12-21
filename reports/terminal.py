"""Readable terminal reports for statistical token analysis."""

from collections import Counter
from collections.abc import Sequence

from TokenLab.analysis.frequency import (
    character_frequency,
    digit_letter_distribution,
    positional_frequency,
)
from TokenLab.analysis.ngrams import repeated_ngrams
from TokenLab.analysis.positional_analysis import positional_entropy
from TokenLab.reports.metadata import ReportMetadata


def render_statistical_report(
    samples: Sequence[str],
    metadata: ReportMetadata,
) -> str:
    """Render a multi-section statistical summary as plain terminal text."""
    metadata.validate_samples(samples)
    characters = character_frequency(samples)
    positions = positional_frequency(samples)
    position_entropies = positional_entropy(samples)
    distribution = digit_letter_distribution(samples)
    ngrams = repeated_ngrams(samples, n=2)
    lengths = Counter(map(len, samples))
    dataset = metadata.dataset
    simulation = metadata.to_dict()["monte_carlo"]

    lines = [
        "TOKENLAB STATISTICAL REPORT",
        "=" * 58,
        f"Dataset source: {dataset.source}",
        f"Dataset identity (SHA-256): {dataset.dataset_id}",
        f"Dataset alphabet: {dataset.alphabet}",
        f"Sample count: {dataset.sample_count}",
        f"Length distribution: {dict(sorted(lengths.items()))}",
        "",
        "CHARACTER FREQUENCY",
    ]
    if characters:
        lines.extend(
            f"  {character!r}: {count}"
            for character, count in sorted(
                characters.items(), key=lambda item: (-item[1], item[0])
            )
        )
    else:
        lines.append("  (no characters)")

    lines.extend(["", "POSITIONAL FREQUENCY AND ENTROPY"])
    for position, counts in sorted(positions.items()):
        lines.append(
            f"  Position {position + 1}: {dict(sorted(counts.items()))} "
            f"| entropy {position_entropies[position]:.3f} bits"
        )

    lines.extend(
        [
            "",
            "DIGIT / LETTER DISTRIBUTION",
            f"  {distribution}",
            "",
            "REPEATED BIGRAMS",
            f"  {dict(ngrams.most_common(10)) or '(none)'}",
            "",
            "MONTE CARLO MAX-FREQUENCY COMPARISON",
        ]
    )
    if simulation["status"] == "complete":
        interval = simulation["confidence_interval"]
        lines.extend(
            [
                f"  Null hypothesis: {metadata.assumptions}",
                f"  Iterations: {simulation['iterations']}",
                f"  Random seed: {simulation['seed']}",
                f"  Observed maximum: {simulation['observed_max_frequency']}",
                f"  Exceedances: {simulation['exceedances']}",
                "  Empirical exceedance rate: "
                f"{simulation['empirical_exceedance_rate']:.6f}",
                f"  Add-one Monte Carlo p-value: {simulation['p_value']:.6f}",
                "  Approx. standard error: "
                + (
                    f"{simulation['standard_error']:.6f}"
                    if simulation["standard_error"] is not None
                    else "unavailable at all-exceedance boundary"
                ),
                "  95% Wilson interval (raw exceedance rate): "
                f"[{interval[0]:.6f}, {interval[1]:.6f}]",
                f"  Evidence: {simulation['evidence']}",
            ]
        )
    else:
        lines.extend(
            [
                f"  Status: {simulation['status']}",
                f"  Iterations: {simulation['iterations']}",
                "  Random seed: not applicable",
                f"  Evidence: {simulation['evidence']}",
            ]
        )
    lines.extend(
        [
            "",
            f"Assumptions: {metadata.assumptions}",
            f"Limitations: {metadata.limitations}",
        ]
    )
    return "\n".join(lines)


def render_experiment_report(
    experiment: str,
    parameters: dict[str, object],
    results: dict[str, object],
    metadata: ReportMetadata,
) -> str:
    """Render experiment metadata and results for terminal display.

    This public helper is retained for consumers building custom offline
    experiments; the current CLI uses the statistical report renderer.
    """
    dataset = metadata.dataset
    return (
        f"Experiment: {experiment}\n"
        f"Dataset source: {dataset.source}\n"
        f"Dataset identity (SHA-256): {dataset.dataset_id}\n"
        f"Dataset alphabet: {dataset.alphabet}\n"
        f"Sample count: {dataset.sample_count}\n"
        f"Monte Carlo settings: {metadata.to_dict()['monte_carlo']}\n"
        f"Parameters: {parameters}\n"
        f"Results: {results}\n"
        f"Assumptions: {metadata.assumptions}\n"
        f"Limitations: {metadata.limitations}"
    )
