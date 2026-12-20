from datetime import datetime, timedelta, timezone
from threading import Event, Lock, Thread, current_thread

from TokenLab.simulation.mock_database import (
    MockTokenDatabase,
    RedemptionStatus,
    create_synthetic_records,
)
from TokenLab.simulation.rate_limiter import RateLimiter
from TokenLab.simulation.redemption_simulator import RedemptionSimulator


def test_synthetic_records_are_inserted_and_redeem_once() -> None:
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    database = MockTokenDatabase()
    tokens = create_synthetic_records(database, count=1, now=now)

    assert len(tokens) == 1
    assert database.redeem(tokens[0], now) is RedemptionStatus.REDEEMED
    assert database.redeem(tokens[0], now) is RedemptionStatus.ALREADY_REDEEMED
    assert database.redeem("not-a-record", now) is RedemptionStatus.INVALID


def test_expired_records_cannot_be_redeemed() -> None:
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    database = MockTokenDatabase()
    database.add_record("SYNTHETIC", now + timedelta(seconds=1), now)

    assert database.redeem("SYNTHETIC", now + timedelta(seconds=1)) is (
        RedemptionStatus.EXPIRED
    )


def test_simultaneous_redemption_attempts_allow_only_one_success() -> None:
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    database = MockTokenDatabase()
    database.add_record("SYNTHETIC", now + timedelta(minutes=1), now)

    class PausingRecords(dict):
        def __init__(self, records: dict) -> None:
            super().__init__(records)
            self.lookup_complete = Event()
            self.continue_first = Event()
            self._paused = False
            self._guard = Lock()

        def get(self, key, default=None):
            record = super().get(key, default)
            with self._guard:
                pause = not self._paused
                self._paused = True
            if pause:
                self.lookup_complete.set()
                if not self.continue_first.wait(timeout=5):
                    raise TimeoutError("test did not release first redemption")
            return record

    class ContentionLock:
        def __init__(self) -> None:
            self.lock = Lock()
            self.contended = Event()

        def __enter__(self):
            if self.lock.locked():
                self.contended.set()
            self.lock.acquire()
            return self

        def __exit__(self, exc_type, exc_value, traceback) -> None:
            self.lock.release()

    blocking_records = PausingRecords(database._records)
    contention_lock = ContentionLock()
    database._records = blocking_records
    database._lock = contention_lock
    results: list[RedemptionStatus] = []

    def redeem() -> None:
        results.append(database.redeem("SYNTHETIC", now))

    first = Thread(target=redeem, name="redemption-first")
    second = Thread(target=redeem, name="redemption-second")
    first.start()
    try:
        assert blocking_records.lookup_complete.wait(timeout=5)
        second.start()
        assert contention_lock.contended.wait(timeout=5)
    finally:
        blocking_records.continue_first.set()
        first.join(timeout=5)
        if second.ident is not None:
            second.join(timeout=5)

    assert not first.is_alive()
    assert not second.is_alive()
    assert results.count(RedemptionStatus.REDEEMED) == 1
    assert results.count(RedemptionStatus.ALREADY_REDEEMED) == 1


def test_rate_limiter_handles_deterministic_out_of_order_thread_schedule() -> None:
    """Reproduce pre-lock timestamp inversion without timing-based sleeps."""
    first_clock_read = Event()
    first_entered_lock = Event()
    second_finished = Event()

    class ScheduledLock:
        def __init__(self) -> None:
            self.lock = Lock()

        def __enter__(self):
            name = current_thread().name
            if name == "request-first":
                if first_clock_read.is_set():
                    first_entered_lock.set()
                    if not second_finished.wait(timeout=5):
                        raise TimeoutError("second request did not complete")
                    self.lock.acquire()
                else:
                    self.lock.acquire()
                    first_entered_lock.set()
            else:
                self.lock.acquire()
            return self

        def __exit__(self, exc_type, exc_value, traceback) -> None:
            self.lock.release()
            if current_thread().name == "request-second":
                second_finished.set()

    def clock() -> float:
        name = current_thread().name
        if name == "request-first":
            first_clock_read.set()
            return 0.0
        if name == "request-second":
            return 100.0
        return 105.0

    limiter = RateLimiter(2, 10.0, clock=clock)
    limiter._lock = ScheduledLock()
    results: dict[str, bool] = {}

    first = Thread(
        target=lambda: results.update(first=limiter.allow("same-client")),
        name="request-first",
    )
    second = Thread(
        target=lambda: results.update(second=limiter.allow("same-client")),
        name="request-second",
    )
    first.start()
    assert first_entered_lock.wait(timeout=5)
    second.start()
    first.join(timeout=5)
    second.join(timeout=5)

    assert not first.is_alive()
    assert not second.is_alive()
    assert results == {"first": True, "second": True}
    assert limiter.allow("same-client")


def test_sliding_window_rate_limit_resets_at_window_boundary() -> None:
    clock_value = [0.0]
    limiter = RateLimiter(2, 10.0, clock=lambda: clock_value[0])

    assert limiter.allow("client")
    assert limiter.allow("client")
    assert not limiter.allow("client")
    clock_value[0] = 10.0
    assert limiter.allow("client")


def test_simulator_reports_replay_and_rate_limit() -> None:
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    database = MockTokenDatabase()
    database.add_record("SYNTHETIC", now + timedelta(minutes=1), now)
    limiter = RateLimiter(2, 60.0)
    simulator = RedemptionSimulator(database, limiter)

    assert simulator.redeem("client", "SYNTHETIC", now) is RedemptionStatus.REDEEMED
    assert simulator.redeem("client", "SYNTHETIC", now) is (
        RedemptionStatus.ALREADY_REDEEMED
    )
    assert simulator.redeem("client", "SYNTHETIC", now) is (
        RedemptionStatus.RATE_LIMITED
    )
