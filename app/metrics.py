"""Prometheus metrics exposed on /metrics."""

from prometheus_client import Counter, Gauge, Histogram, Info

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests handled by the app",
    ["method", "path", "status"],
)

LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0),
)

IN_PROGRESS = Gauge("http_requests_in_progress", "Requests currently being handled")

LINKS_CREATED = Counter("shortener_links_created_total", "Short links created")
REDIRECTS = Counter("shortener_redirects_total", "Successful redirects served")
LINKS_STORED = Gauge("shortener_links_stored", "Number of links currently stored")

APP_INFO = Info("shortener_app", "Static information about the running app")
