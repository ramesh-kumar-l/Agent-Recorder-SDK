"""S3BlobStore: a content-addressed BlobStore over S3-compatible object storage
(Phase 7).

Keys are ``<prefix><sha256(content)>`` so the store is content-addressed and
naturally deduplicating, mirroring ``LocalBlobStore``. It talks to a minimal
``ObjectClient`` protocol — satisfied by a real ``boto3`` S3 client (built via
:func:`s3_blob_store`, requires the ``[s3]`` extra) or an in-memory fake in
tests. See project-memory-bank/09-storage-model.md and adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

import hashlib
from typing import Any, Protocol, runtime_checkable

from agent_recorder.domain.errors import DependencyError, StorageError


@runtime_checkable
class ObjectClient(Protocol):
    """The slice of an S3 client this store uses (boto3-compatible)."""

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> Any: ...

    def get_object(self, *, Bucket: str, Key: str) -> Any: ...

    def head_object(self, *, Bucket: str, Key: str) -> Any: ...


class S3BlobStore:
    """Content-addressed BlobStore backed by an S3-compatible bucket."""

    def __init__(self, bucket: str, client: ObjectClient, *, prefix: str = "") -> None:
        self._bucket = bucket
        self._client = client
        self._prefix = prefix

    def _key(self, ref: str) -> str:
        return f"{self._prefix}{ref}"

    def put(self, content: bytes) -> str:
        ref = hashlib.sha256(content).hexdigest()
        try:
            self._client.put_object(Bucket=self._bucket, Key=self._key(ref), Body=content)
        except Exception as exc:
            raise StorageError(f"failed to put blob {ref}: {exc}") from exc
        return ref

    def get(self, ref: str) -> bytes | None:
        # Content-addressed reads: a retrieval failure means the blob is absent.
        try:
            resp = self._client.get_object(Bucket=self._bucket, Key=self._key(ref))
        except Exception:
            return None
        body = resp["Body"] if isinstance(resp, dict) else resp.Body
        data: bytes = body.read()
        return data

    def exists(self, ref: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=self._key(ref))
            return True
        except Exception:
            return False


def s3_blob_store(bucket: str, *, prefix: str = "", **client_kwargs: Any) -> S3BlobStore:
    """Build an S3BlobStore over a real boto3 client (requires ``[s3]`` extra)."""
    try:
        import boto3  # type: ignore[import-not-found]
    except ModuleNotFoundError as exc:
        raise DependencyError(
            "the s3 blob store requires the 's3' extra: "
            "pip install agent-recorder[s3]"
        ) from exc
    client = boto3.client("s3", **client_kwargs)
    return S3BlobStore(bucket, client, prefix=prefix)
