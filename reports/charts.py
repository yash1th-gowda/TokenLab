"""Headless Matplotlib chart exports."""

import io
import json
from collections.abc import Sequence
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from TokenLab.analysis.frequency import character_frequency
from TokenLab.reports.metadata import ReportMetadata


def export_character_frequency_chart(
    samples: Sequence[str],
    destination: str | Path,
    metadata: ReportMetadata,
    *,
    overwrite: bool = False,
) -> Path:
    """Save a provenance-validated character-frequency chart as PNG."""
    metadata.validate_samples(samples)
    frequencies = character_frequency(samples)
    if not frequencies:
        raise ValueError("samples must contain at least one character")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)

    labels = sorted(frequencies)
    dataset = metadata.dataset
    simulation = metadata.to_dict()["monte_carlo"]
    figure = Figure(figsize=(10, 6), constrained_layout=True)
    FigureCanvasAgg(figure)
    axes = figure.add_subplot(1, 1, 1)
    axes.bar(labels, [frequencies[label] for label in labels])
    axes.set_title(
        "Character Frequency\n"
        f"Source: {dataset.source} | Samples: {dataset.sample_count}\n"
        f"Dataset SHA-256: {dataset.dataset_id}"
    )
    axes.set_xlabel("Character")
    axes.set_ylabel("Count")
    figure.text(
        0.01,
        0.01,
        f"Assumptions: {metadata.assumptions}\n"
        f"Limitations: {metadata.limitations}\n"
        f"Monte Carlo: {simulation['status']}; "
        f"seed={simulation['seed']}; iterations={simulation['iterations']}; "
        f"p-value={simulation['p_value']}; "
        f"uncertainty={simulation['confidence_interval']}",
        fontsize=7,
        wrap=True,
    )

    image = io.BytesIO()
    figure.savefig(
        image,
        format="png",
        dpi=150,
        metadata={
            "Title": "TokenLab character-frequency report",
            "Description": json.dumps(metadata.to_dict(), sort_keys=True),
        },
    )
    figure.clear()
    mode = "wb" if overwrite else "xb"
    with path.open(mode) as file:
        file.write(image.getvalue())
    return path
