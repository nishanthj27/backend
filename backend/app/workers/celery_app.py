"""
Celery application configuration.
Broker + backend: Upstash Redis (free tier, 10k commands/day).
"""

from celery import Celery
from kombu import Queue
from app.core.config import settings

celery_app = Celery(
    "videoforge",
    broker=settings.redis_url,
    backend=settings.celery_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    # ── Serialization ─────────────────────────────────────────────────
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # ── Routing ───────────────────────────────────────────────────────
    task_queues=(
        Queue("default"),
        Queue("pipeline"),
        Queue("cloud"),
    ),
    task_default_queue="pipeline",
    # ── Retries / timeouts ────────────────────────────────────────────
    task_acks_late=True,                          # re-queue on worker crash
    task_reject_on_worker_lost=True,
    task_soft_time_limit=settings.TASK_TIMEOUT_SECONDS,
    task_time_limit=settings.TASK_TIMEOUT_SECONDS + 60,
    # ── Result expiry ─────────────────────────────────────────────────
    result_expires=86400 * 7,                     # 7 days
    # ── Concurrency (free Render has 0.1 CPU) ─────────────────────────
    worker_concurrency=2,
    worker_prefetch_multiplier=1,
    # ── Logging ───────────────────────────────────────────────────────
    worker_log_format="%(asctime)s | %(levelname)s | %(message)s",
    worker_task_log_format="%(asctime)s | %(levelname)s | %(task_name)s[%(task_id)s] | %(message)s",
    # ── Beat schedule (optional cleanup job) ─────────────────────────
    beat_schedule={},
)
