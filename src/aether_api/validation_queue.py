"""Azure Storage Queue dispatch for local validation status processing."""

from __future__ import annotations

import json


class ValidationQueueUnavailable(RuntimeError):
    """Raised when the validation queue cannot accept a run."""


def enqueue_validation_run(run_id: str, token: str) -> None:
    try:
        from azure.core.exceptions import AzureError, ResourceExistsError
    except ImportError as error:
        raise ValidationQueueUnavailable("Azure Storage Queue support is not installed.") from error

    try:
        from aether_api.queue_clients import create_queue_client

        queue = create_queue_client("validation-runs")
        try:
            try:
                queue.create_queue()
            except ResourceExistsError:
                pass
            queue.send_message(
                json.dumps({"runId": run_id, "token": token}),
                visibility_timeout=5,
            )
        finally:
            queue.close()
    except (ImportError, ValueError) as error:
        raise ValidationQueueUnavailable("Validation queue storage is not configured.") from error
    except (OSError, AzureError) as error:
        raise ValidationQueueUnavailable("Validation queue could not accept the run.") from error