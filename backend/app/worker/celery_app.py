from celery import Celery
import platform

import sys
from pathlib import Path

# Add app directory to path for imports (must be before importing config!)
sys.path.append(str(Path(__file__).resolve().parents[1]))

from config import settings

celery_app = Celery(
    "legal_diff_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["worker.tasks"]
)

# Явно импортируем задачи для регистрации
try:
    from worker import tasks  # noqa: F401
except ImportError as e:
    print(f"[Celery] Warning: Could not import tasks: {e}")

# Use 'solo' pool on Windows (prefork doesn't work well on Windows)
# Use 'prefork' on Linux/Unix for better performance
worker_pool = 'solo' if platform.system() == 'Windows' else 'prefork'

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    # Note: worker_pool should be set via --pool flag when starting worker
    # Use: --pool=solo on Windows, --pool=prefork on Linux
)

