
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import hashlib
import json


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def sha256_json(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()


class Role(str, Enum):
    ADVISOR = "advisor"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMINISTRATOR = "administrator"


class ApprovalDecision(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    REQUEST_CHANGES = "request_changes"
    OVERRIDE_APPROVE = "override_approve"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"
    EXPIRED = "expired"


@dataclass(frozen=True)
class ApprovalRequest:
    request_id: str
    portfolio_id: str
    proposal_id: str
    proposal: dict[str, Any]
    proposal_hash: str
    submitted_by: str
    submitted_at: str
    expires_at: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    decision_by: str | None = None
    decision_at: str | None = None
    decision: ApprovalDecision | None = None
    decision_reason: str | None = None
    version: int = 1



@dataclass(frozen=True)
class ExecutionAuthorization:
    request_id: str
    portfolio_id: str
    proposal_id: str
    proposal_hash: str
    authorized_by: str
    authorized_at: str
    audit_event_hash: str
    eligible_for_execution: bool = True
    execution_enabled: bool = False
