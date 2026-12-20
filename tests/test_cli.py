from TokenLab.main import main
import TokenLab.main as cli
from TokenLab.data.dataset import load_token_dataset


def test_menu_exits_cleanly(monkeypatch, capsys) -> None:
    monkeypatch.setattr("builtins.input", lambda _: "5")

    main()

    assert "Exiting TokenLab." in capsys.readouterr().out


def test_invalid_menu_option_is_reported(monkeypatch, capsys) -> None:
    choices = iter(["invalid", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))

    main()

    assert "Invalid option. Choose 1-5." in capsys.readouterr().out


def test_menu_runs_labs_and_exports_to_selected_directory(
    monkeypatch, capsys, tmp_path
) -> None:
    choices = iter(["1", "2", "3", "4", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))

    main(iterations=100, output_directory=tmp_path / "output")

    output = capsys.readouterr().out
    assert "TOKENLAB STATISTICAL REPORT" in output
    assert "Mersenne Twister token (NOT for secrets)" in output
    assert "Replay: already_redeemed" in output
    assert "Rate-limit check: rate_limited" in output
    report_files = list((tmp_path / "output" / "synthetic").rglob("statistics.csv"))
    assert len(report_files) == 1
    run_directory = report_files[0].parent
    assert (run_directory / "character_frequency.png").is_file()
    assert (run_directory / "experiment.json").is_file()


def test_cli_uses_only_explicit_local_dataset_and_separates_exports(
    monkeypatch, capsys, tmp_path
) -> None:
    dataset_path = tmp_path / "research.txt"
    dataset_path.write_text("AB12\nCD34\n", encoding="utf-8")
    choices = iter(["1", "3", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))

    cli.cli(
        [
            "--dataset",
            str(dataset_path),
            "--iterations",
            "20",
            "--seed",
            "17",
            "--output-dir",
            str(tmp_path / "reports"),
        ]
    )

    output = capsys.readouterr().out
    assert f"Dataset source: {dataset_path.resolve()}" in output
    assert "Sample count: 2" in output
    assert "Random seed: 17" in output
    report_files = list((tmp_path / "reports").rglob("statistics.csv"))
    assert len(report_files) == 1
    assert report_files[0].parents[2].name == "local"


def test_cli_does_not_fall_back_when_local_dataset_is_missing(
    capsys, tmp_path
) -> None:
    missing_dataset = tmp_path / "missing.txt"

    try:
        cli.cli(["--dataset", str(missing_dataset)])
    except SystemExit as error:
        assert error.code == 2
    else:
        raise AssertionError("CLI accepted a missing dataset")

    assert "cannot load selected dataset" in capsys.readouterr().err


def test_exports_preserve_runs_and_changed_contents_at_same_path(
    monkeypatch, tmp_path
) -> None:
    dataset_path = tmp_path / "research.txt"
    dataset_path.write_text("AB12\nCD34\n", encoding="utf-8")

    original = load_token_dataset(dataset_path)
    assert len(original.content_digest) == 64
    output_root = tmp_path / "reports"
    cli._export_analysis(original, iterations=10, seed=1, report_root=output_root)
    cli._export_analysis(original, iterations=10, seed=2, report_root=output_root)
    original_root = cli._dataset_report_directory(original, output_root)
    original_runs = list(original_root.iterdir())
    assert len(original_runs) == 2
    assert all((run / "experiment.json").is_file() for run in original_runs)

    dataset_path.write_text("AB12\nCD35\n", encoding="utf-8")
    changed = load_token_dataset(dataset_path)
    assert changed.source == original.source
    assert changed.content_digest != original.content_digest
    cli._export_analysis(changed, iterations=10, seed=3, report_root=output_root)

    changed_root = cli._dataset_report_directory(changed, output_root)
    assert changed_root != original_root
    assert len(list(changed_root.iterdir())) == 1
    assert all((run / "experiment.json").is_file() for run in original_runs)
