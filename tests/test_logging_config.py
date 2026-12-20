from TokenLab.logging_config import get_logger


def test_get_logger_uses_tokenlab_namespace() -> None:
    logger = get_logger("analysis")

    assert logger.name == "TokenLab.analysis"
