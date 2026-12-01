
from __future__ import annotations

from pathlib import Path
from threading import RLock
from typing import Any
import json

from .models import canonical_json, sha256_json


class AuditIntegrityError(RuntimeError):
    """Raised when the audit chain is invalid."""


class AuditChainStore:
    """
    Append-only, hash-linked JSONL audit log.

    This provides tamper evidence, not legally immutable storage.
    It is intended for a single application process.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()

    def _read_events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []

        events = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise AuditIntegrityError(
                        f"Invalid JSON in audit log at line {line_number}"
                    ) from exc
        return events

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            events = self._read_events()
            previous_hash = (
                events[-1]["event_hash"] if events else "GENESIS"
            )

            record = dict(event)
            record["sequence"] = len(events) + 1
            record["previous_hash"] = previous_hash
            record["event_hash"] = sha256_json(record)

            with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(canonical_json(record) + "\n")
                handle.flush()

            return record

    def read_all(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read_events()

    def verify(self) -> bool:
        with self._lock:
            events = self._read_events()
            previous_hash = "GENESIS"

            for expected_sequence, event in enumerate(events, start=1):
                if event.get("sequence") != expected_sequence:
                    return False

                if event.get("previous_hash") != previous_hash:
                    return False

                stored_hash = event.get("event_hash")
                unsigned = {
                    key: value
                    for key, value in event.items()
                    if key != "event_hash"
                }

                if stored_hash != sha256_json(unsigned):
                    return False

                previous_hash = stored_hash

            return True
