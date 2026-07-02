"""File-storage values independent of storage technology."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: str
    size_bytes: int
