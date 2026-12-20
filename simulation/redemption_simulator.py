"""Offline redemption flow combining atomic validation and rate limiting."""

from datetime import datetime

from TokenLab.simulation.mock_database import (
    MockTokenDatabase,
    RedemptionStatus,
)
from TokenLab.simulation.rate_limiter import RateLimiter


class RedemptionSimulator:
    """Simulate redemption without networking or persistent storage."""

    def __init__(
        self,
        database: MockTokenDatabase,
        rate_limiter: RateLimiter,
    ) -> None:
        self._database = database
        self._rate_limiter = rate_limiter

    def redeem(
        self,
        client_id: str,
        token: str,
        now: datetime | None = None,
    ) -> RedemptionStatus:
        """Apply per-client limits, then perform atomic mock redemption."""
        if not self._rate_limiter.allow(client_id):
            return RedemptionStatus.RATE_LIMITED
        return self._database.redeem(token, now)
