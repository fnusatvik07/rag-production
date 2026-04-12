"""Async ingestion queue — processes document ingestion in the background."""

from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from queue import Empty, Queue

import structlog

logger = structlog.stdlib.get_logger("rag_pipeline.queue")


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class IngestionJob:
    """Represents a document ingestion task."""

    job_id: str
    file_path: str
    original_name: str
    status: JobStatus = JobStatus.QUEUED
    created_at: float = field(default_factory=time.time)
    completed_at: float | None = None
    chunks_created: int = 0
    error: str | None = None


class IngestionQueue:
    """Background queue for document ingestion.

    Runs a worker thread that processes ingestion jobs sequentially.
    Tracks job status so the API can report progress.

    Parameters
    ----------
    max_history:
        Maximum number of completed jobs to retain for status queries.
    """

    def __init__(self, max_history: int = 50) -> None:
        self._queue: Queue[IngestionJob] = Queue()
        self._jobs: OrderedDict[str, IngestionJob] = OrderedDict()
        self._lock = threading.Lock()
        self._max_history = max_history
        self._worker: threading.Thread | None = None
        self._running = False
        self._pipeline: object | None = None  # Set via set_pipeline()

    def set_pipeline(self, pipeline: object) -> None:
        """Set the RagPipeline instance used for ingestion."""
        self._pipeline = pipeline

    def start(self) -> None:
        """Start the background worker thread."""
        if self._running:
            return
        self._running = True
        self._worker = threading.Thread(
            target=self._process_loop, daemon=True, name="ingestion-worker"
        )
        self._worker.start()
        logger.info("ingestion_queue_started")

    def stop(self) -> None:
        """Stop the background worker thread."""
        self._running = False
        if self._worker:
            self._worker.join(timeout=5)
        logger.info("ingestion_queue_stopped")

    def submit(self, file_path: str, original_name: str) -> str:
        """Submit a new ingestion job. Returns the job ID."""
        job_id = uuid.uuid4().hex[:12]
        job = IngestionJob(job_id=job_id, file_path=file_path, original_name=original_name)

        with self._lock:
            self._jobs[job_id] = job
            self._trim_history()

        self._queue.put(job)
        logger.info("job_submitted", job_id=job_id, file=original_name)
        return job_id

    def get_job(self, job_id: str) -> IngestionJob | None:
        """Get the status of a job by ID."""
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, limit: int = 20) -> list[IngestionJob]:
        """List recent jobs, newest first."""
        with self._lock:
            jobs = list(self._jobs.values())
        return list(reversed(jobs[-limit:]))

    def _process_loop(self) -> None:
        """Worker loop — processes jobs from the queue."""
        while self._running:
            try:
                job = self._queue.get(timeout=1)
            except Empty:
                continue

            job.status = JobStatus.PROCESSING
            logger.info("job_processing", job_id=job.job_id, file=job.original_name)

            try:
                if self._pipeline is None:
                    raise RuntimeError("Pipeline not set on ingestion queue")
                count = self._pipeline.ingest(Path(job.file_path))  # type: ignore[attr-defined]
                job.chunks_created = count
                job.status = JobStatus.COMPLETED
                job.completed_at = time.time()
                logger.info(
                    "job_completed",
                    job_id=job.job_id,
                    chunks=count,
                    duration=round(job.completed_at - job.created_at, 2),
                )
            except Exception as exc:
                job.status = JobStatus.FAILED
                job.error = str(exc)
                job.completed_at = time.time()
                logger.error("job_failed", job_id=job.job_id, error=str(exc))

    def _trim_history(self) -> None:
        """Remove oldest completed jobs if we exceed max_history."""
        while len(self._jobs) > self._max_history:
            oldest_key = next(iter(self._jobs))
            oldest = self._jobs[oldest_key]
            if oldest.status in (JobStatus.COMPLETED, JobStatus.FAILED):
                del self._jobs[oldest_key]
            else:
                break
