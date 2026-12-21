"""Shared dataset and Monte Carlo metadata for report outputs."""

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

from TokenLab.analysis.monte_carlo import (
    ANALYSIS_LIMITATIONS,
    NULL_HYPOTHESIS,
    MonteCarloResult,
)
from TokenLab.data.dataset import DatasetProvenance, dataset_content_digest


@dataclass(frozen=True)
class ReportMetadata:
    """Validated dataset provenance and explicit simulation/report settings."""

    dataset: DatasetProvenance
    monte_carlo_result: MonteCarloResult | None
    assumptions: str = NULL_HYPOTHESIS
    limitations: str = ANALYSIS_LIMITATIONS

    def __post_init__(self) -> None:
        """Ensure simulation results belong to this exact dataset."""
        if (
            self.monte_carlo_result is not None
            and self.monte_carlo_result.dataset_id != self.dataset.dataset_id
        ):
            raise ValueError(
                "Monte Carlo result dataset identity does not match report "
                "dataset provenance"
            )

    def validate_samples(self, samples: Sequence[str]) -> None:
        """Reject reports whose samples do not match their provenance."""
        if len(samples) != self.dataset.sample_count:
            raise ValueError(
                "sample count does not match report dataset provenance"
            )
        if dataset_content_digest(tuple(samples), self.dataset.alphabet) != (
            self.dataset.dataset_id
        ):
            raise ValueError("samples do not match report dataset identity")
        allowed = set(self.dataset.alphabet)
        if any(set(sample) - allowed for sample in samples):
            raise ValueError("samples contain characters outside report alphabet")

    def to_dict(self) -> dict[str, Any]:
        """Return the same explicit metadata shape for every output format."""
        simulation: dict[str, Any]
        result = self.monte_carlo_result
        if result is None:
            simulation = {
                "status": "not_run",
                "seed": None,
                "iterations": 0,
                "p_value": None,
                "empirical_exceedance_rate": None,
                "standard_error": None,
                "confidence_interval": None,
                "observed_max_frequency": None,
                "exceedances": None,
                "significance_threshold": None,
                "evidence": "Monte Carlo simulation was not run.",
            }
        else:
            simulation = asdict(result)
            simulation["confidence_interval"] = list(result.confidence_interval)
            simulation = {
                "status": "complete",
                **simulation,
                "evidence": result.evidence_summary,
            }
        return {
            "dataset": asdict(self.dataset),
            "monte_carlo": simulation,
            "assumptions": self.assumptions,
            "limitations": self.limitations,
        }
