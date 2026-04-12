"""Tests for the async ingestion queue."""

from __future__ import annotations

import time
from unittest.mock import MagicMock

from rag_pipeline.queue import IngestionQueue, JobStatus


class TestIngestionQueue:
    def test_submit_returns_job_id(self):
        queue = IngestionQueue()
        job_id = queue.submit("/tmp/test.pdf", "test.pdf")
        assert isinstance(job_id, str)
        assert len(job_id) == 12

    def test_get_job_returns_submitted_job(self):
        queue = IngestionQueue()
        job_id = queue.submit("/tmp/test.pdf", "test.pdf")
        job = queue.get_job(job_id)
        assert job is not None
        assert job.job_id == job_id
        assert job.original_name == "test.pdf"
        assert job.status == JobStatus.QUEUED

    def test_get_nonexistent_job_returns_none(self):
        queue = IngestionQueue()
        assert queue.get_job("nonexistent") is None

    def test_list_jobs_returns_recent(self):
        queue = IngestionQueue()
        queue.submit("/tmp/1.pdf", "1.pdf")
        queue.submit("/tmp/2.pdf", "2.pdf")
        jobs = queue.list_jobs()
        assert len(jobs) == 2
        # Newest first
        assert jobs[0].original_name == "2.pdf"

    def test_worker_processes_job(self):
        queue = IngestionQueue()
        mock_pipeline = MagicMock()
        mock_pipeline.ingest.return_value = 42
        queue.set_pipeline(mock_pipeline)
        queue.start()

        job_id = queue.submit("/tmp/test.pdf", "test.pdf")
        time.sleep(0.5)

        job = queue.get_job(job_id)
        assert job is not None
        assert job.status == JobStatus.COMPLETED
        assert job.chunks_created == 42
        queue.stop()

    def test_worker_handles_failure(self):
        queue = IngestionQueue()
        mock_pipeline = MagicMock()
        mock_pipeline.ingest.side_effect = RuntimeError("ingestion failed")
        queue.set_pipeline(mock_pipeline)
        queue.start()

        job_id = queue.submit("/tmp/test.pdf", "test.pdf")
        time.sleep(0.5)

        job = queue.get_job(job_id)
        assert job is not None
        assert job.status == JobStatus.FAILED
        assert "ingestion failed" in job.error
        queue.stop()

    def test_max_history_trim(self):
        queue = IngestionQueue(max_history=3)
        mock_pipeline = MagicMock()
        mock_pipeline.ingest.return_value = 1
        queue.set_pipeline(mock_pipeline)
        queue.start()

        for i in range(5):
            queue.submit(f"/tmp/{i}.pdf", f"{i}.pdf")
        time.sleep(1)

        jobs = queue.list_jobs()
        assert len(jobs) <= 3
        queue.stop()

    def test_start_is_idempotent(self):
        queue = IngestionQueue()
        queue.start()
        queue.start()  # Should not raise
        queue.stop()

    def test_stop_without_start(self):
        queue = IngestionQueue()
        queue.stop()  # Should not raise
