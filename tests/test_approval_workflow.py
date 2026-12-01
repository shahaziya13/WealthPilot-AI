
from datetime import timedelta

import pytest

from wealthpilot.approval import (
    ApprovalDecision,
    ApprovalService,
    ApprovalStatus,
    InvalidTransition,
    PermissionDenied,
    ProposalIntegrityError,
    Role,
)
from wealthpilot.approval.models import utc_now


@pytest.fixture
def service(tmp_path):
    return ApprovalService(tmp_path / "approval_audit.jsonl")


@pytest.fixture
def pending_request(service):
    return service.submit(
        portfolio_id="PORT-001",
        proposal_id="PROP-001",
        proposal={
            "trades": [
                {"symbol": "SEC-001", "side": "BUY", "quantity": 10}
            ],
            "currency": "INR",
        },
        submitted_by="advisor-01",
        role=Role.ADVISOR,
        expires_at=utc_now() + timedelta(hours=1),
    )


def test_submit_creates_pending_request(pending_request):
    assert pending_request.status == ApprovalStatus.PENDING
    assert pending_request.proposal_hash
    assert pending_request.version == 1


def test_advisor_can_approve(service, pending_request):
    result = service.decide(
        request_id=pending_request.request_id,
        actor="advisor-02",
        role=Role.ADVISOR,
        decision=ApprovalDecision.APPROVE,
        reason="Reviewed portfolio drift and proposed allocation.",
    )
    assert result.status == ApprovalStatus.APPROVED
    assert result.decision_by == "advisor-02"


def test_rejection_requires_reason(service, pending_request):
    with pytest.raises(ValueError, match="reason"):
        service.decide(
            request_id=pending_request.request_id,
            actor="advisor-02",
            role=Role.ADVISOR,
            decision=ApprovalDecision.REJECT,
            reason="",
        )


def test_rejected_proposal_cannot_be_authorized(service, pending_request):
    service.decide(
        request_id=pending_request.request_id,
        actor="advisor-02",
        role=Role.ADVISOR,
        decision=ApprovalDecision.REJECT,
        reason="Risk limit exceeded.",
    )
    with pytest.raises(InvalidTransition):
        service.authorize_for_execution(pending_request.request_id)


def test_unauthorized_role_cannot_approve(service, pending_request):
    with pytest.raises(PermissionDenied):
        service.decide(
            request_id=pending_request.request_id,
            actor="admin-01",
            role=Role.ADMINISTRATOR,
            decision=ApprovalDecision.APPROVE,
            reason="",
        )


def test_only_compliance_can_override(service, pending_request):
    with pytest.raises(PermissionDenied):
        service.decide(
            request_id=pending_request.request_id,
            actor="advisor-02",
            role=Role.ADVISOR,
            decision=ApprovalDecision.OVERRIDE_APPROVE,
            reason="Override requested.",
        )


def test_compliance_override_requires_reason(service, pending_request):
    with pytest.raises(ValueError, match="reason"):
        service.decide(
            request_id=pending_request.request_id,
            actor="compliance-01",
            role=Role.COMPLIANCE_OFFICER,
            decision=ApprovalDecision.OVERRIDE_APPROVE,
            reason="",
        )


def test_compliance_can_override_with_reason(service, pending_request):
    result = service.decide(
        request_id=pending_request.request_id,
        actor="compliance-01",
        role=Role.COMPLIANCE_OFFICER,
        decision=ApprovalDecision.OVERRIDE_APPROVE,
        reason="Exception reviewed and documented.",
    )
    assert result.status == ApprovalStatus.APPROVED
    assert result.decision == ApprovalDecision.OVERRIDE_APPROVE


def test_approved_request_returns_eligibility_not_execution(service, pending_request):
    service.decide(
        request_id=pending_request.request_id,
        actor="advisor-02",
        role=Role.ADVISOR,
        decision=ApprovalDecision.APPROVE,
        reason="Reviewed and approved.",
    )
    authorization = service.authorize_for_execution(pending_request.request_id)

    assert authorization.eligible_for_execution is True
    assert authorization.execution_enabled is False


def test_pending_request_cannot_be_authorized(service, pending_request):
    with pytest.raises(InvalidTransition):
        service.authorize_for_execution(pending_request.request_id)


def test_proposal_mutation_is_detected(service, pending_request):
    pending_request.proposal["currency"] = "USD"

    with pytest.raises(ProposalIntegrityError):
        service.decide(
            request_id=pending_request.request_id,
            actor="advisor-02",
            role=Role.ADVISOR,
            decision=ApprovalDecision.APPROVE,
            reason="Reviewed.",
        )


def test_audit_history_is_hash_linked(service, pending_request):
    service.decide(
        request_id=pending_request.request_id,
        actor="advisor-02",
        role=Role.ADVISOR,
        decision=ApprovalDecision.APPROVE,
        reason="Reviewed.",
    )

    history = service.history(pending_request.request_id)
    assert len(history) == 2
    assert history[0]["previous_hash"] == "GENESIS"
    assert history[1]["previous_hash"] == history[0]["event_hash"]
    assert service.audit.verify()


def test_audit_tampering_is_detected(service, pending_request):
    service.decide(
        request_id=pending_request.request_id,
        actor="advisor-02",
        role=Role.ADVISOR,
        decision=ApprovalDecision.APPROVE,
        reason="Reviewed.",
    )

    content = service.audit.path.read_text(encoding="utf-8")
    service.audit.path.write_text(
        content.replace("Reviewed.", "Tampered!"),
        encoding="utf-8",
    )

    assert service.audit.verify() is False
    with pytest.raises(ProposalIntegrityError):
        service.authorize_for_execution(pending_request.request_id)


def test_expired_request_cannot_be_approved(service, pending_request, monkeypatch):
    from datetime import timezone

    future = utc_now() + timedelta(hours=2)
    monkeypatch.setattr(
        "wealthpilot.approval.service.utc_now",
        lambda: future,
    )

    expired = service.get_request(pending_request.request_id)
    assert expired.status == ApprovalStatus.EXPIRED

    with pytest.raises(InvalidTransition):
        service.decide(
            request_id=pending_request.request_id,
            actor="advisor-02",
            role=Role.ADVISOR,
            decision=ApprovalDecision.APPROVE,
            reason="Too late.",
        )
