"""Menu-driven entry point for the offline TokenLab laboratory."""

import argparse
import logging
import secrets
import uuid
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from TokenLab.analysis.monte_carlo import monte_carlo_max_frequency
from TokenLab.cryptography.base36 import decode_base36, encode_base36
from TokenLab.cryptography.csprng import (
    DEFAULT_ALPHABET,
    SYNTHETIC_TOKEN_PREFIX,
    generate_insecure_demo_token,
    generate_secure_token,
    generate_synthetic_token_batch,
)
from TokenLab.cryptography.hmac_lab import (
    generate_hmac_sha256,
    verify_hmac_sha256,
)
from TokenLab.cryptography.uuid_lab import (
    generate_uuid1,
    generate_uuid4,
    generate_uuid5,
)
from TokenLab.data.dataset import TokenDataset, load_synthetic_dataset, load_token_dataset
from TokenLab.logging_config import configure_logging, get_logger
from TokenLab.reports.charts import export_character_frequency_chart
from TokenLab.reports.export import (
    export_statistical_csv,
    export_synthetic_token_batch,
    record_experiment,
)
from TokenLab.reports.metadata import ReportMetadata
from TokenLab.reports.storage import resolve_report_directory
from TokenLab.reports.terminal import render_statistical_report
from TokenLab.simulation.mock_database import (
    MockTokenDatabase,
    create_synthetic_records,
)
from TokenLab.simulation.rate_limiter import RateLimiter
from TokenLab.simulation.redemption_simulator import RedemptionSimulator

_LOGGER = get_logger("cli")


def _show_analysis(
    dataset: TokenDataset,
    iterations: int,
    seed: int,
) -> None:
    """Run and display statistical analysis for exactly one selected dataset."""
    result = monte_carlo_max_frequency(
        dataset.samples,
        dataset.alphabet,
        iterations=iterations,
        seed=seed,
    )
    print(
        render_statistical_report(
            dataset.samples,
            ReportMetadata(dataset.provenance, result),
        )
    )


def _dataset_report_directory(
    dataset: TokenDataset,
    report_root: Path,
) -> Path:
    """Return a source-separated directory keyed by the full content digest."""
    source_kind = (
        "synthetic"
        if dataset.source.startswith("bundled synthetic")
        else "local"
    )
    return report_root / source_kind / dataset.content_digest


def _export_analysis(
    dataset: TokenDataset,
    iterations: int,
    seed: int,
    report_root: Path,
) -> None:
    """Export reports for the selected dataset without mixing sources."""
    result = monte_carlo_max_frequency(
        dataset.samples,
        dataset.alphabet,
        iterations=iterations,
        seed=seed,
    )
    metadata = ReportMetadata(dataset.provenance, result)
    report_directory = (
        _dataset_report_directory(dataset, report_root) / f"run-{uuid.uuid4().hex}"
    )
    report_directory.mkdir(parents=True, exist_ok=False)
    csv_path = export_statistical_csv(
        dataset.samples,
        report_directory / "statistics.csv",
        metadata,
    )
    chart_path = export_character_frequency_chart(
        dataset.samples,
        report_directory / "character_frequency.png",
        metadata,
    )
    experiment_path = record_experiment(
        "token-sample-frequency",
        {
            "sample_count": dataset.sample_count,
            "iterations": iterations,
            "seed": seed,
            "alphabet": dataset.alphabet,
        },
        asdict(result),
        report_directory / "experiment.json",
        metadata,
    )
    print(f"CSV: {csv_path}")
    print(f"Chart: {chart_path}")
    print(f"Experiment record: {experiment_path}")


def _show_cryptography_lab() -> None:
    """Display secure/insecure RNG, UUID, HMAC, and Base36 examples."""
    print("CSPRNG token (synthetic):", generate_secure_token(12))
    print(
        "Mersenne Twister token (NOT for secrets):",
        generate_insecure_demo_token(12, seed=42),
    )
    print("UUIDv1 (may expose metadata):", generate_uuid1())
    print("UUIDv4:", generate_uuid4())
    print("UUIDv5:", generate_uuid5("tokenlab.example.invalid"))

    key = secrets.token_bytes(32)
    message = b"TokenLab offline HMAC demonstration"
    signature = generate_hmac_sha256(key, message)
    print("HMAC-SHA256 verification:", verify_hmac_sha256(key, message, signature))

    encoded = encode_base36(12345)
    print(f"Base36 12345 -> {encoded} -> {decode_base36(encoded)}")


def _show_redemption_demo() -> None:
    """Demonstrate expiry-aware, single-use synthetic redemption locally."""
    database = MockTokenDatabase()
    tokens = create_synthetic_records(database, count=1, ttl_seconds=300)
    simulator = RedemptionSimulator(database, RateLimiter(2, 60.0))
    synthetic_token = tokens[0]
    print("Synthetic-only test token:", synthetic_token)
    print("First request:", simulator.redeem("demo-client", synthetic_token).value)
    print("Replay:", simulator.redeem("demo-client", synthetic_token).value)
    print("Rate-limit check:", simulator.redeem("demo-client", synthetic_token).value)


def _show_synthetic_batch_generator(report_root: Path) -> None:
    """Generate and export five marked fictional tokens for offline testing."""
    batch_size = 5
    token_length = 14
    tokens = generate_synthetic_token_batch(
        count=batch_size,
        length=token_length,
        alphabet=DEFAULT_ALPHABET,
    )
    metadata: dict[str, object] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "alphabet": DEFAULT_ALPHABET,
        "token_length": token_length,
        "batch_size": batch_size,
        "generation_method": "Python secrets.choice (system CSPRNG)",
        "token_prefix": SYNTHETIC_TOKEN_PREFIX,
        "classification": "SYNTHETIC - NOT A REDEMPTION CODE",
    }
    batch_directory = (
        report_root
        / "synthetic-token-batches"
        / f"run-{uuid.uuid4().hex}"
    )
    csv_path, json_path = export_synthetic_token_batch(
        tokens,
        metadata,
        batch_directory,
    )
    print("SYNTHETIC TOKENS (fictional; not valid redemption codes):")
    for token in tokens:
        print(f"  SYNTHETIC: {token}")
    print(f"Synthetic batch CSV: {csv_path}")
    print(f"Synthetic batch JSON: {json_path}")


def main(
    dataset: TokenDataset | None = None,
    iterations: int = 100_000,
    seed: int = 42,
    output_directory: str | Path | None = None,
) -> None:
    """Run the menu using the supplied dataset or bundled synthetic samples."""
    configure_logging()
    if iterations < 1:
        raise ValueError("iterations must be positive")
    selected_dataset = dataset if dataset is not None else load_synthetic_dataset()
    report_root = resolve_report_directory(output_directory)
    actions = {
        "1": (
            "Statistical analysis",
            lambda: _show_analysis(selected_dataset, iterations, seed),
        ),
        "2": ("Cryptographic laboratory", _show_cryptography_lab),
        "3": (
            "Export selected-dataset reports",
            lambda: _export_analysis(
                selected_dataset,
                iterations,
                seed,
                report_root,
            ),
        ),
        "4": ("Offline redemption simulation", _show_redemption_demo),
        "5": (
            "Synthetic Batch Generator",
            lambda: _show_synthetic_batch_generator(report_root),
        ),
    }

    while True:
        print(
            "\nTokenLab (offline synthetic-data laboratory)\n"
            f"Selected dataset: {selected_dataset.source}\n"
            "1. Statistical analysis\n"
            "2. Cryptographic laboratory\n"
            "3. Export selected-dataset reports\n"
            "4. Offline redemption simulation\n"
            "5. Synthetic Batch Generator\n"
            "6. Exit"
        )
        try:
            choice = input("Select an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting TokenLab.")
            return

        if choice == "6":
            print("Exiting TokenLab.")
            return
        action = actions.get(choice)
        if action is None:
            print("Invalid option. Choose 1-6.")
            continue
        print(f"\n{action[0]}")
        try:
            action[1]()
        except (OSError, ValueError) as error:
            _LOGGER.error("Unable to complete %s: %s", action[0], error)


def cli(argv: Sequence[str] | None = None) -> int:
    """Parse explicit local-dataset and Monte Carlo configuration options."""
    parser = argparse.ArgumentParser(description="Offline TokenLab research toolkit")
    parser.add_argument(
        "--dataset",
        type=Path,
        help="local file containing one sample per line; never merged with bundled data",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=100_000,
        help="Monte Carlo iterations (default: 100000)",
    )
    parser.add_argument("--seed", type=int, default=42, help="reproducible random seed")
    parser.add_argument(
        "--output-dir",
        type=Path,
        help=(
            "report output directory (overrides TOKENLAB_REPORT_DIR and the "
            "platform default)"
        ),
    )
    arguments = parser.parse_args(argv)
    if arguments.iterations < 1:
        parser.error("--iterations must be positive")
    try:
        dataset = (
            load_token_dataset(arguments.dataset)
            if arguments.dataset is not None
            else load_synthetic_dataset()
        )
    except (OSError, ValueError) as error:
        parser.error(f"cannot load selected dataset: {error}")

    main(
        dataset,
        arguments.iterations,
        arguments.seed,
        output_directory=arguments.output_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
