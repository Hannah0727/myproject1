# apps/core/tasks.py
import logging

from celery import shared_task


logger = logging.getLogger(__name__)


@shared_task
def log_beat_heartbeat():
    """僅用於課堂驗證 Beat → Worker 的流程，不更動任何資料。"""
    logger.info("Celery Beat heartbeat task completed.")
