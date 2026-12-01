
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4

from .models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalStatus,
    ExecutionAuthorization,
    Role,
    sha256_json,
    utc_now,
)
from .store import AuditChainStore


class ApprovalError(RuntimeError):
    """Base exception for approval workflow errors."""


class PermissionDenied(ApprovalError):
    pass


class InvalidTransition(ApprovalError):
    pass


class ProposalIntegrityError(ApprovalError):
    pass


class ApprovalService:
    """
    Human approval workflow.

    Records approval decisions and produces an eligibility record.
    It never places or executes trades.
    """

    def __init__(self, audit_path: str | Path):
        self.audit = AuditChainStore(audit_path)
        self._requests: dict[str, ApprovalRequest] = {}
        self._lock = RLock()

    @staticmethod
    def _parse_time(value: str) -> datetime:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError("Timestamps must include a timezone")
        return parsed.astimezone(timezone.utc)

    def _record(self, actor: str, role: Role, action: str,
                request: ApprovalRequest, details: dict[str, Any] | None = None):
        return self.audit.append({
            "timestamp": utc_now().isoformat(),
            "actor": actor,
            "role": role.value,
            "action": action,
            "request_id": request.request_id,
            "portfolio_id": request.portfolio_id,
            "proposal_id": request.proposal_id,
            "proposal_hash": request.proposal_hash,
            "details": details or {},
        })

    def submit(
        self,
        *,
        portfolio_id: str,
        proposal_id: str,
        proposal: dict[str, Any],
        submitted_by: str,
        role: Role,
        expires_at: datetime,
    ) -> ApprovalRequest:
        if role not in (Role.ADVISOR, Role.ADMINISTRATOR):
            raise PermissionDenied("Only an advisor or administrator can submit proposals")
        if not submitted_by.strip() or not portfolio_id.strip() or not proposal_id.strip():
            raise ValueError("Actor, portfolio ID and proposal ID are required")
        if not isinstance(proposal, dict) or not proposal:
            raise ValueError("Proposal must be a non-empty dictionary")
        if expires_at.tzinfo is None:
            raise ValueError("Expiry timestamp must include a timezone")
        if expires_at <= utc_now():
            raise ValueError("Expiry timestamp must be in the future")

        # Validate that the proposal can be safely serialized and hashed.
        proposal_copy = dict(proposal)
        proposal_hash = sha256_json(proposal_copy)

        with self._lock:
            request_id = str(uuid4())
            request = ApprovalRequest(
                request_id=request_id,
                portfolio_id=portfolio_id,
                proposal_id=proposal_id,
                proposal=proposal_copy,
                proposal_hash=proposal_hash,
                submitted_by=submitted_by,
                submitted_at=utc_now().isoformat(),
                expires_at=expires_at.astimezone(timezone.utc).isoformat(),
            )
            self._requests[request_id] = request
            self._record(
                submitted_by, role, "proposal_submitted", request
            )
            return request

    def get_request(self, request_id: str) -> ApprovalRequest:
        with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                raise KeyError(f"Unknown approval request: {request_id}")
            return self._expire_if_needed(request)

    def _expire_if_needed(self, request: ApprovalRequest) -> ApprovalRequest:
        if (
            request.status == ApprovalStatus.PENDING
            and utc_now() >= self._parse_time(request.expires_at)
        ):
            expired = replace(
                request,
                status=ApprovalStatus.EXPIRED,
                version=request.version + 1,
            )
            self._requests[request.request_id] = expired
            self._record(
                "system", Role.ADMINISTRATOR, "proposal_expired", expired
            )
            return expired
        return request

    def decide(
        self,
        *,
        request_id: str,
        actor: str,
        role: Role,
        decision: ApprovalDecision,
        reason: str,
    ) -> ApprovalRequest:
        if not actor.strip():
            raise ValueError("Actor is required")
        if not isinstance(decision, ApprovalDecision):
            raise ValueError("Decision must be an ApprovalDecision")
        if decision in (
            ApprovalDecision.REJECT,
            ApprovalDecision.REQUEST_CHANGES,
            ApprovalDecision.OVERRIDE_APPROVE,
        ) and not reason.strip():
            raise ValueError("A reason is mandatory for this decision")

        if decision == ApprovalDecision.OVERRIDE_APPROVE:
            if role != Role.COMPLIANCE_OFFICER:
                raise PermissionDenied(
                    "Only a compliance officer can perform an override approval"
                )
        elif role != Role.ADVISOR:
            raise PermissionDenied(
                "Only an advisor can make a standard approval decision"
            )

        with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                raise KeyError(f"Unknown approval request: {request_id}")

            request = self._expire_if_needed(request)
            if request.status != ApprovalStatus.PENDING:
                raise InvalidTransition(
                    f"Cannot decide a request in status: {request.status.value}"
                )

            if sha256_json(request.proposal) != request.proposal_hash:
                raise ProposalIntegrityError("Proposal content has changed")

            status_map = {
                ApprovalDecision.APPROVE: ApprovalStatus.APPROVED,
                ApprovalDecision.REJECT: ApprovalStatus.REJECTED,
                ApprovalDecision.REQUEST_CHANGES: ApprovalStatus.CHANGES_REQUESTED,
                ApprovalDecision.OVERRIDE_APPROVE: ApprovalStatus.APPROVED,
            }

            updated = replace(
                request,
                status=status_map[decision],
                decision_by=actor,
                decision_at=utc_now().isoformat(),
                decision=decision,
                decision_reason=reason.strip() or None,
                version=request.version + 1,
            )
            self._requests[request_id] = updated

            self._record(
                actor,
                role,
                "approval_decision",
                updated,
                {"decision": decision.value, "reason": reason.strip()},
            )
            return updated

    def authorize_for_execution(
        self, request_id: str
    ) -> ExecutionAuthorization:
        """
        Check whether a proposal has valid human approval.

        Returns an eligibility record only. It does not enable or execute trading.
        """
        with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                raise KeyError(f"Unknown approval request: {request_id}")

            request = self._expire_if_needed(request)

            if request.status != ApprovalStatus.APPROVED:
                raise InvalidTransition(
                    "Execution eligibility denied: proposal is not approved"
                )

            if sha256_json(request.proposal) != request.proposal_hash:
                raise ProposalIntegrityError("Proposal content has changed")

            if not self.audit.verify():
                raise ProposalIntegrityError("Audit chain integrity verification failed")

            events = self.audit.read_all()
            matching = [
                event for event in events
                if event["request_id"] == request_id
                and event["action"] == "approval_decision"
            ]
            if not matching:
                raise ProposalIntegrityError("Approval decision audit record is missing")

            approval_event = matching[-1]
            if approval_event["details"].get("decision") not in (
                ApprovalDecision.APPROVE.value,
                ApprovalDecision.OVERRIDE_APPROVE.value,
            ):
                raise ProposalIntegrityError("Audit record does not show approval")

            return ExecutionAuthorization(
                request_id=request.request_id,
                portfolio_id=request.portfolio_id,
                proposal_id=request.proposal_id,
                proposal_hash=request.proposal_hash,
                authorized_by=request.decision_by or "",
                authorized_at=utc_now().isoformat(),
                audit_event_hash=approval_event["event_hash"],
                eligible_for_execution=True,
                execution_enabled=False,
            )

    def history(self, request_id: str) -> list[dict[str, Any]]:
        with self._lock:
            if request_id not in self._requests:
                raise KeyError(f"Unknown approval request: {request_id}")
            return [
                event for event in self.audit.read_all()
                if event.get("request_id") == request_id
            ]
