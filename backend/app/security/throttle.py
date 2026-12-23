import threading
import time
from collections.abc import Callable


class LoginThrottle:
    """Limits failed logins per key in a sliding window.

    Kept in memory, which is sufficient because the backend runs as a single process.
    """

    def __init__(
        self,
        max_failures: int = 10,
        window_seconds: int = 300,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._max_failures = max_failures
        self._window = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, key: str) -> int:
        """Seconds until another attempt is allowed, or 0."""
        with self._lock:
            self._prune()
            failures = self._failures.get(key, [])
            if len(failures) < self._max_failures:
                return 0
            return max(1, round(failures[-self._max_failures] + self._window - self._clock()))

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._failures.setdefault(key, []).append(self._clock())

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)

    def _prune(self) -> None:
        cutoff = self._clock() - self._window
        for key, times in list(self._failures.items()):
            recent = [t for t in times if t > cutoff]
            if recent:
                self._failures[key] = recent
            else:
                del self._failures[key]
