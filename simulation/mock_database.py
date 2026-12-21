"""Thread-safe in-memory storage for fictional synthetic redemption records."""

import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum

from TokenLab.cryptography.csprng import generate_secure_token

SIMULATOR_TOKEN_PREFIX = "TL-SIM-SYNTH-"


class RedemptionStatus(str, Enum):
    """Possible outcomes from an atomic mock-database redemption."""

    REDEEMED = "redeemed"
    INVALID = "invalid"
    EXPIRED = "expired"
    ALREADY_REDEEMED = "already_redeemed"
    RATE_LIMITED = "rate_limited"


@dataclass
class _RedemptionRecord:
    token: str
    issued_at: datetime
    expires_at: datetime
    redeemed_at: datetime | None = None


def _utc_now(value: datetime | None = None) -> datetime:
    timestamp = value or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return timestamp.astimezone(timezone.utc)


class MockTokenDatabase:
    """An ephemeral, process-local database for synthetic test records."""

    def __init__(self) -> None:
        self._records: dict[str, _RedemptionRecord] = {}
        self._lock = threading.Lock()

    def add_record(
        self,
        token: str,
        expires_at: datetime,
        issued_at: datetime | None = None,
    ) -> None:
        """Insert one fictional record, rejecting duplicates and bad dates."""
        if not token:
            raise ValueError("token must not be empty")
        issued = _utc_now(issued_at)
        expires = _utc_now(expires_at)
        if expires <= issued:
            raise ValueError("expires_at must be later than issued_at")
        with self._lock:
            if token in self._records:
                raise ValueError("token already exists")
            self._records[token] = _RedemptionRecord(token, issued, expires)

    def redeem(
        self,
        token: str,
        now: datetime | None = None,
    ) -> RedemptionStatus:
        """Validate expiry and mark a token redeemed as one atomic operation."""
        with self._lock:
            timestamp = _utc_now(now)
            record = self._records.get(token)
            if record is None:
                return RedemptionStatus.INVALID
            if record.expires_at <= timestamp:
                return RedemptionStatus.EXPIRED
            if record.redeemed_at is not None:
                return RedemptionStatus.ALREADY_REDEEMED
            record.redeemed_at = timestamp
            return RedemptionStatus.REDEEMED


def create_synthetic_records(
    database: MockTokenDatabase,
    count: int = 5,
    ttl_seconds: int = 3600,
    now: datetime | None = None,
) -> list[str]:
    """Populate the mock database with newly generated, fictional records."""
    if count < 0:
        raise ValueError("count must not be negative")
    if ttl_seconds < 1:
        raise ValueError("ttl_seconds must be positive")

    issued_at = _utc_now(now)
    expiration = issued_at + timedelta(seconds=ttl_seconds)
    tokens: list[str] = []
    for _ in range(count):
        token = f"{SIMULATOR_TOKEN_PREFIX}{generate_secure_token()}"
        database.add_record(token, expiration, issued_at)
        tokens.append(token)
    return tokens
