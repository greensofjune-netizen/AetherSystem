"""Azure Storage Queue clients for local development and managed identities."""

from __future__ import annotations

import os

from azure.storage.queue import QueueClient, TextBase64EncodePolicy


def create_queue_client(queue_name: str) -> QueueClient:
    environment = os.environ.get("ENVIRONMENT", "development").strip().lower()
    connection_string = os.environ.get("STORAGE_CONNECTION_STRING", "").strip()
    if connection_string and environment not in {"preview", "production"}:
        return QueueClient.from_connection_string(
            connection_string,
            queue_name=queue_name,
            message_encode_policy=TextBase64EncodePolicy(),
        )

    service_uri = os.environ.get("STORAGE_QUEUE_SERVICE_URI", "").strip()
    if not service_uri:
        raise ValueError("Storage queue service URI is not configured.")

    if environment in {"preview", "production"}:
        from azure.identity import ManagedIdentityCredential

        credential = ManagedIdentityCredential()
    else:
        from azure.identity import DefaultAzureCredential

        credential = DefaultAzureCredential()

    return QueueClient(
        service_uri,
        queue_name,
        credential=credential,
        message_encode_policy=TextBase64EncodePolicy(),
    )