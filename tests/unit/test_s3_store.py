"""Unit tests for S3BlobStore with an in-memory fake ObjectClient.

Covers: put/get/exists, content-addressing (sha256 keys), prefix support,
missing blob returns None, and s3_blob_store lazy-import guard.
"""

from __future__ import annotations

import hashlib
import io
from typing import Any

import pytest

from agent_recorder.adapters.storage.s3_blob_store import ObjectClient, S3BlobStore
from agent_recorder.domain.errors import DependencyError


class _FakeS3:
    """Minimal in-memory ObjectClient."""

    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> Any:
        self._objects[f"{Bucket}/{Key}"] = Body
        return {}

    def get_object(self, *, Bucket: str, Key: str) -> Any:
        full = f"{Bucket}/{Key}"
        if full not in self._objects:
            raise KeyError(f"NoSuchKey: {full}")
        return {"Body": io.BytesIO(self._objects[full])}

    def head_object(self, *, Bucket: str, Key: str) -> Any:
        full = f"{Bucket}/{Key}"
        if full not in self._objects:
            raise KeyError(f"NoSuchKey: {full}")
        return {}


def _store(prefix: str = "") -> S3BlobStore:
    return S3BlobStore("test-bucket", _FakeS3(), prefix=prefix)


def test_put_returns_sha256_ref() -> None:
    store = _store()
    data = b"hello"
    ref = store.put(data)
    assert ref == hashlib.sha256(data).hexdigest()


def test_get_returns_content() -> None:
    store = _store()
    data = b"hello world"
    ref = store.put(data)
    assert store.get(ref) == data


def test_get_missing_returns_none() -> None:
    store = _store()
    assert store.get("nonexistent_sha256") is None


def test_exists_true_after_put() -> None:
    store = _store()
    ref = store.put(b"some data")
    assert store.exists(ref)


def test_exists_false_before_put() -> None:
    store = _store()
    assert not store.exists("nonexistent_sha256")


def test_content_addressed_deduplication() -> None:
    fake = _FakeS3()
    store = S3BlobStore("bucket", fake)
    data = b"dedup"
    ref1 = store.put(data)
    ref2 = store.put(data)
    assert ref1 == ref2


def test_prefix_is_applied_to_key() -> None:
    fake = _FakeS3()
    store = S3BlobStore("bucket", fake, prefix="traces/")
    data = b"prefixed"
    ref = store.put(data)
    # The key in the fake S3 should include the prefix
    expected_key = f"traces/{ref}"
    assert f"bucket/{expected_key}" in fake._objects


def test_protocol_satisfied_by_fake() -> None:
    assert isinstance(_FakeS3(), ObjectClient)


def test_s3_blob_store_raises_dependency_error() -> None:
    """s3_blob_store must raise DependencyError (not ImportError) when boto3 absent."""
    import sys

    original = sys.modules.get("boto3", None)
    sys.modules["boto3"] = None  # type: ignore[assignment]
    try:
        from agent_recorder.adapters.storage.s3_blob_store import s3_blob_store
        with pytest.raises(DependencyError, match="s3"):
            s3_blob_store("test-bucket")
    finally:
        if original is None:
            sys.modules.pop("boto3", None)
        else:
            sys.modules["boto3"] = original
