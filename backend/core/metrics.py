"""
Detex — Prometheus Metrics.

Custom application metrics exposed via django-prometheus.
"""

from prometheus_client import Counter, Gauge, Histogram

# ═══════════════════════════════
# Counters
# ═══════════════════════════════
SCANS_TOTAL = Counter(
    'detex_scans_total',
    'Total number of scans processed',
    ['scan_type', 'language', 'plan', 'classification'],
)

HUMANIZE_TOTAL = Counter(
    'detex_humanize_total',
    'Total number of humanizations',
    ['language', 'intensity'],
)

API_REQUESTS_TOTAL = Counter(
    'detex_api_requests_total',
    'Total API requests',
    ['endpoint', 'method', 'status'],
)

ERRORS_TOTAL = Counter(
    'detex_errors_total',
    'Total errors',
    ['service', 'error_type'],
)

# ═══════════════════════════════
# Histograms
# ═══════════════════════════════
SCAN_DURATION = Histogram(
    'detex_scan_duration_seconds',
    'Scan processing time in seconds',
    ['layer'],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
)

API_LATENCY = Histogram(
    'detex_api_latency_seconds',
    'API response latency in seconds',
    ['endpoint'],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

ML_INFERENCE_DURATION = Histogram(
    'detex_ml_inference_seconds',
    'ML inference time in seconds',
    ['model', 'layer'],
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# ═══════════════════════════════
# Gauges
# ═══════════════════════════════
ACTIVE_USERS = Gauge(
    'detex_active_users',
    'Currently active users (last 5 minutes)',
)

QUEUE_SIZE = Gauge(
    'detex_queue_size',
    'Celery queue size',
    ['queue'],
)

GPU_MEMORY = Gauge(
    'detex_gpu_memory_bytes',
    'GPU memory usage in bytes',
    ['device'],
)
