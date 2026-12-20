"""Platform-appropriate user-writable report storage paths."""

import os
import sys
from pathlib import Path

REPORT_DIRECTORY_ENV = "TOKENLAB_REPORT_DIR"


def resolve_report_directory(override: str | Path | None = None) -> Path:
    """Resolve an explicit, environment-configured, or platform default path."""
    configured = override
    if configured is None:
        configured = os.environ.get(REPORT_DIRECTORY_ENV)
    if configured is not None:
        return Path(configured).expanduser().resolve()

    if os.name == "nt":
        root = os.environ.get("LOCALAPPDATA")
        base = Path(root) if root else Path.home() / "AppData" / "Local"
        return base / "TokenLab" / "reports"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "TokenLab" / "reports"

    root = os.environ.get("XDG_DATA_HOME")
    base = Path(root).expanduser() if root else Path.home() / ".local" / "share"
    return base / "tokenlab" / "reports"
