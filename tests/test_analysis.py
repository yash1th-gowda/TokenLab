import pytest

from TokenLab.analysis.entropy import shannon_entropy
from TokenLab.analysis.frequency import (
    character_frequency,
    digit_letter_distribution,
    positional_frequency,
)
from TokenLab.analysis.monte_carlo import (
    MonteCarloResult,
    monte_carlo_max_frequency,
)
from TokenLab.analysis.ngrams import repeated_ngrams
from TokenLab.analysis.positional_analysis import positional_entropy
from TokenLab.data.dataset import TokenDataset
from TokenLab.reports.metadata import ReportMetadata


def test_character_and_positional_frequency() -> None:
    assert character_frequency(["A1", "AB"]) == {"A": 2, "1": 1, "B": 1}
    assert positional_frequency(["A1", "AB"]) == {
        0: {"A": 2},
        1: {"1": 1, "B": 1},
    }


def test_digit_letter_distribution_includes_other_characters() -> None:
    assert digit_letter_distribution(["A1-"]) == {
        "digits": 1,
        "letters": 1,
        "other": 1,
    }


def test_shannon_entropy_and_empty_input() -> None:
    assert shannon_entropy(["A", "B"]) == pytest.approx(1.0)
    assert shannon_entropy([]) == 0.0


def test_positional_entropy_handles_ragged_samples() -> None:
    assert positional_entropy(["AB", "A"]) == {0: 0.0, 1: 0.0}


def test_repeated_ngrams_counts_overlapping_occurrences() -> None:
    assert repeated_ngrams(["AAAA"], n=2) == {"AA": 3}


def test_monte_carlo_is_reproducible_and_uses_add_one_correction() -> None:
    first = monte_carlo_max_frequency(["AAB", "ABB"], "AB", 20, seed=7)
    second = monte_carlo_max_frequency(["AAB", "ABB"], "AB", 20, seed=7)

    assert first == second
    assert first.dataset_id == TokenDataset(
        ("AAB", "ABB"), "test", "AB"
    ).content_digest
    assert first.p_value == pytest.approx((first.exceedances + 1) / 21)
    assert first.confidence_interval[0] <= first.empirical_exceedance_rate
    assert first.empirical_exceedance_rate <= first.confidence_interval[1]
    if first.exceedances == first.iterations:
        assert first.standard_error is None
    else:
        assert first.standard_error is not None
        assert first.standard_error >= 0


def test_monte_carlo_supports_100000_iterations_and_classifies_evidence() -> None:
    result = monte_carlo_max_frequency(["A" * 12], "AB", 100_000, seed=13)

    assert result.iterations == 100_000
    assert result.seed == 13
    assert 0 < result.p_value < 0.05
    assert result.statistically_significant
    assert "exploratory only" in result.evidence_summary


def test_monte_carlo_all_exceedances_preserves_p_value_and_interval() -> None:
    result = monte_carlo_max_frequency(["A"], "AB", 8, seed=3)

    assert result.exceedances == 8
    assert result.p_value == 1.0
    assert result.standard_error is None
    assert result.confidence_interval[0] < result.confidence_interval[1] == 1.0


@pytest.mark.parametrize(
    "interval",
    [(0.03, 0.06), (0.01, 0.05), (0.05, 0.08)],
)
def test_monte_carlo_reports_threshold_overlap_as_inconclusive(
    interval: tuple[float, float],
) -> None:
    result = MonteCarloResult(
        observed_max_frequency=10,
        exceedances=3,
        iterations=100,
        empirical_exceedance_rate=0.03,
        p_value=0.0396,
        standard_error=0.019,
        confidence_interval=interval,
        seed=11,
    )

    assert result.statistically_significant
    assert "Inconclusive" in result.evidence_summary
    assert "overlaps the significance threshold" in result.evidence_summary


def test_monte_carlo_reports_significance_when_interval_is_below_threshold() -> None:
    result = MonteCarloResult(
        observed_max_frequency=10,
        exceedances=0,
        iterations=100,
        empirical_exceedance_rate=0.0,
        p_value=1 / 101,
        standard_error=0.0099,
        confidence_interval=(0.0, 0.035),
        seed=11,
    )

    assert "Nominally statistically significant" in result.evidence_summary


def test_report_metadata_rejects_monte_carlo_result_for_other_dataset() -> None:
    analyzed_samples = ["AAB", "ABB"]
    analyzed = monte_carlo_max_frequency(analyzed_samples, "AB", 10, seed=5)
    unrelated = TokenDataset(("AAA", "BBB"), "other dataset", "AB")

    with pytest.raises(ValueError, match="dataset identity"):
        ReportMetadata(unrelated.provenance, analyzed)


def test_report_metadata_rejects_unbound_monte_carlo_result() -> None:
    dataset = TokenDataset(("AAB", "ABB"), "test", "AB")
    result = MonteCarloResult(
        observed_max_frequency=4,
        exceedances=1,
        iterations=10,
        empirical_exceedance_rate=0.1,
        p_value=2 / 11,
        standard_error=0.1,
        confidence_interval=(0.02, 0.4),
        seed=3,
    )

    with pytest.raises(ValueError, match="dataset identity"):
        ReportMetadata(dataset.provenance, result)


@pytest.mark.parametrize(
    ("samples", "alphabet", "iterations"),
    [([], "AB", 10), (["AB"], "", 10), (["AB"], "ABC", 0), (["AX"], "AB", 10)],
)
def test_monte_carlo_rejects_invalid_inputs(
    samples: list[str], alphabet: str, iterations: int
) -> None:
    with pytest.raises(ValueError):
        monte_carlo_max_frequency(samples, alphabet, iterations)
