"""Thread-safe in-process runtime metrics & telemetry collector for MarketMind AI."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
import time


@dataclass
class _RouteStats:
    count: int = 0
    errors: int = 0
    total_latency_ms: float = 0.0


class RuntimeMetricsCollector:
    """Tracks request volume, status-class distribution, and average latency."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._started_monotonic = time.monotonic()
        self.started_at = datetime.now(timezone.utc)
        self._total_requests = 0
        self._error_requests = 0
        self._total_latency_ms = 0.0
        self._by_status_class: dict[str, int] = defaultdict(int)
        self._by_route: dict[str, _RouteStats] = defaultdict(_RouteStats)

    def record(self, *, method: str, path: str, status_code: int, latency_ms: float) -> None:
        status_bucket = f"{status_code // 100}xx"
        route_key = f"{method} {self._normalize_path(path)}"
        with self._lock:
            self._total_requests += 1
            if status_code >= 400:
                self._error_requests += 1
            self._total_latency_ms += latency_ms
            self._by_status_class[status_bucket] += 1
            stats = self._by_route[route_key]
            stats.count += 1
            if status_code >= 400:
                stats.errors += 1
            stats.total_latency_ms += latency_ms

    def snapshot(self) -> dict:
        with self._lock:
            total = self._total_requests
            avg_ms = round(self._total_latency_ms / total, 2) if total else 0.0
            top_routes = sorted(
                (
                    {
                        "route": route,
                        "count": st.count,
                        "errors": st.errors,
                        "avg_latency_ms": round(st.total_latency_ms / st.count, 2) if st.count else 0.0,
                    }
                    for route, st in self._by_route.items()
                ),
                key=lambda item: item["count"],
                reverse=True,
            )[:12]
            return {
                "started_at": self.started_at,
                "uptime_seconds": round(time.monotonic() - self._started_monotonic, 2),
                "total_requests": total,
                "error_requests": self._error_requests,
                "avg_latency_ms": avg_ms,
                "requests_by_status_class": dict(self._by_status_class),
                "top_routes": top_routes,
            }

    @staticmethod
    def _normalize_path(path: str) -> str:
        """Collapse UUID path segments to keep telemetry cardinality bounded."""
        parts = path.split("/")
        normalized: list[str] = []
        for seg in parts:
            if len(seg) == 36 and seg.count("-") == 4:
                normalized.append("{id}")
            else:
                normalized.append(seg)
        return "/".join(normalized)

