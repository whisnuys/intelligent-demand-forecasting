"""Small deterministic file, checksum, and JSON helpers used across the pipeline."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    """Compute a lowercase hexadecimal SHA-256 checksum."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    """Compute a lowercase hexadecimal SHA-256 checksum for bytes."""
    return hashlib.sha256(payload).hexdigest()


def json_bytes(payload: Any, *, indent: int = 2) -> bytes:
    """Serialize JSON deterministically as UTF-8 bytes with a trailing newline."""
    text = json.dumps(payload, indent=indent, ensure_ascii=False, sort_keys=True)
    return (text + "\n").encode("utf-8")


def atomic_write_bytes(path: Path, payload: bytes) -> None:
    """Write bytes atomically by replacing a file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def write_json(path: Path, payload: Any) -> str:
    """Atomically write JSON and return the SHA-256 of the written bytes."""
    data = json_bytes(payload)
    atomic_write_bytes(path, data)
    return sha256_bytes(data)


def write_json_checksum(path: Path) -> tuple[str, Path]:
    """Atomically write the sidecar hex SHA-256 for an existing JSON file."""
    digest = sha256_file(path)
    checksum_path = path.with_suffix(".sha256")
    atomic_write_bytes(checksum_path, (digest + "\n").encode("ascii"))
    return digest, checksum_path
