
# Day 09 – Human-in-the-Loop Approval and Oversight

## Objective

Implement a controlled human approval workflow between portfolio recommendations and any future execution system.

## Implemented capabilities

- Proposal submission and unique request IDs.
- Advisor approval, rejection and change requests.
- Compliance officer override approval with a mandatory reason.
- Role-based decision permissions.
- Proposal expiry checks.
- Proposal content integrity verification using SHA-256.
- Hash-linked JSONL audit records.
- Audit-chain integrity verification.
- Execution eligibility checks.
- Explicit separation between approval and trade execution.

## Approval lifecycle

1. A recommendation is submitted.
2. The service creates a pending approval request.
3. An authorised human reviews the proposal.
4. The reviewer approves, rejects, requests changes, or performs an authorised compliance override.
5. The service records the decision in the audit chain.
6. The eligibility check verifies approval, expiry, proposal integrity and audit integrity.
7. An eligibility record may be returned. No order is submitted or executed.

## Security and operational boundaries

This implementation is a local development foundation, not a production identity or approval platform.

- Request storage is in memory and is lost when the process restarts.
- The JSONL audit log is hash-linked and tamper-evident, but is not WORM storage or a digital signature.
- The lock protects operations within one process; it is not distributed database locking.
- Roles are application-level labels, not authenticated identities.
- Production deployment requires persistent transactional storage, authenticated identity, MFA, signed audit events, key management, monitoring and access-control integration.
- Execution remains disabled.

## Data provenance

The demonstration uses synthetic proposal data. It does not represent live client portfolios, real market orders or actual investment recommendations.

## Verification

Run:

```powershell
python -m pytest tests\test_approval_workflow.py -v
python -m pytest -v
python scripts\run_approval_demo.py
```
