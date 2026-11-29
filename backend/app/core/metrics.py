"""In-process request counters rendered in Prometheus text format."""

from collections import defaultdict
from threading import Lock


class RequestMetrics:
    def __init__(self) -> None:
        self._counts: dict[tuple[str, int], int] = defaultdict(int)
        self._durations: dict[tuple[str, int], float] = defaultdict(float)
        self._lock = Lock()

    def record(self, method: str, status_code: int, duration_seconds: float) -> None:
        with self._lock:
            key = (method, status_code)
            self._counts[key] += 1
            self._durations[key] += duration_seconds

    def render(self, user_count: int, document_count: int) -> str:
        with self._lock:
            records = list(self._counts.items())
            durations = dict(self._durations)
        lines = [
            "# HELP nexus_up Whether the API process is responding.",
            "# TYPE nexus_up gauge",
            "nexus_up 1",
            "# HELP nexus_users_total Number of persisted user accounts.",
            "# TYPE nexus_users_total gauge",
            f"nexus_users_total {user_count}",
            "# HELP nexus_documents_total Number of persisted documents.",
            "# TYPE nexus_documents_total gauge",
            f"nexus_documents_total {document_count}",
            "# HELP nexus_http_requests_total Completed HTTP requests by method and status.",
            "# TYPE nexus_http_requests_total counter",
        ]
        for (method, status_code), count in sorted(records):
            labels = f'method="{method}",status="{status_code}"'
            lines.append(f"nexus_http_requests_total{{{labels}}} {count}")
            lines.append(f"nexus_http_request_duration_seconds_sum{{{labels}}} {durations[(method, status_code)]:.6f}")
        return "\n".join(lines) + "\n"


request_metrics = RequestMetrics()
