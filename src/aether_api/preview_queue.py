"""Azure Storage Queue dispatch for explicitly approved local preview checks."""

from __future__ import annotations

import json


class PreviewQueueUnavailable(RuntimeError):
    """Raised when the configured preview queue cannot accept a job."""


def enqueue_preview_job(job_id: str, token: str) -> None:
    try:
        from azure.core.exceptions import AzureError, ResourceExistsError
    except ImportError as error:
        raise PreviewQueueUnavailable("Azure Storage Queue support is not installed.") from error

    try:
        from aether_api.queue_clients import create_queue_client

        queue = create_queue_client("preview-jobs")
        try:
            try:
                queue.create_queue()
            except ResourceExistsError:
                pass
            queue.send_message(
                json.dumps({"jobId": job_id, "token": token}),
                visibility_timeout=5,
            )
        finally:
            queue.close()
    except (ImportError, ValueError) as error:
        raise PreviewQueueUnavailable("Preview queue storage is not configured.") from error
    except (OSError, AzureError) as error:
        raise PreviewQueueUnavailable("Preview queue could not accept the job.") from error
