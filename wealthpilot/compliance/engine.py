import hashlib
import json
import math
from typing import Any

from .models import ComplianceFinding, ComplianceReport, ComplianceStatus
from .rules import CompliancePolicy

class ComplianceEngine:
    """Deterministic fail-closed checks. Never executes or authorises trades."""
    def __init__(self, policy: CompliancePolicy | None = None):
        self.policy = policy or CompliancePolicy()

    @staticmethod
    def _num(value: Any):
        try:
            x = float(value)
            return x if math.isfinite(x) else None
        except (TypeError, ValueError):
            return None

    def evaluate(self, proposal: dict[str, Any]) -> ComplianceReport:
        proposal = proposal if isinstance(proposal, dict) else {}
        p = proposal.get("portfolio") if isinstance(proposal.get("portfolio"), dict) else {}
        t = proposal.get("trade") if isinstance(proposal.get("trade"), dict) else {}
        s = proposal.get("security") if isinstance(proposal.get("security"), dict) else {}
        findings: list[ComplianceFinding] = []

        def add(code, title, severity, status, message, evidence=None, remediation=""):
            findings.append(ComplianceFinding(code, title, severity, status, message, evidence or {}, remediation))

        pid = str(p.get("portfolio_id", "")).strip()
        if self.policy.require_portfolio_id and not pid:
            pid = "UNKNOWN"
            add("PORTFOLIO_ID_MISSING","Portfolio identity","CRITICAL","BLOCKED",
                "Portfolio identifier is missing.",remediation="Provide a verified portfolio_id.")
        else:
            add("PORTFOLIO_ID_PRESENT","Portfolio identity","INFO","PASS","Portfolio identifier is present.",{"portfolio_id":pid})

        pv = self._num(p.get("market_value_inr"))
        if pv is None or (self.policy.require_positive_portfolio_value and pv <= 0):
            add("PORTFOLIO_VALUE_INVALID","Portfolio valuation","CRITICAL","BLOCKED",
                "Portfolio value must be finite and positive.",{"market_value_inr":p.get("market_value_inr")},
                "Supply a current, validated positive market value.")
        else:
            add("PORTFOLIO_VALUE_VALID","Portfolio valuation","INFO","PASS","Portfolio value is valid.",{"market_value_inr":pv})

        action = str(t.get("action","")).upper()
        if action not in self.policy.allowed_trade_actions:
            add("TRADE_ACTION_INVALID","Permitted trade action","HIGH","BLOCKED",
                "Trade action is missing or not permitted.",{"action":action,"allowed":list(self.policy.allowed_trade_actions)},
                "Use a permitted trade action.")
        else:
            add("TRADE_ACTION_ALLOWED","Permitted trade action","INFO","PASS","Trade action is permitted.",{"action":action})

        notional = self._num(t.get("notional_inr"))
        if notional is None or notional < 0:
            add("TRADE_NOTIONAL_INVALID","Trade notional","CRITICAL","BLOCKED",
                "Trade notional must be finite and non-negative.",{"notional_inr":t.get("notional_inr")},
                "Provide a valid trade notional.")
        elif pv is None or pv <= 0:
            add("TRADE_SIZE_UNVERIFIABLE","Trade size","CRITICAL","BLOCKED",
                "Trade size cannot be checked without a valid portfolio value.")
        else:
            ratio = notional / pv
            if ratio > self.policy.max_trade_to_portfolio_value:
                add("TRADE_SIZE_LIMIT_EXCEEDED","Trade size limit","HIGH","BLOCKED",
                    "Trade exceeds configured portfolio-value limit.",{"ratio":ratio,"limit":self.policy.max_trade_to_portfolio_value},
                    "Rework the trade and submit a fresh proposal.")
            else:
                add("TRADE_SIZE_WITHIN_LIMIT","Trade size limit","INFO","PASS",
                    "Trade is within configured portfolio-value limit.",{"ratio":ratio,"limit":self.policy.max_trade_to_portfolio_value})

        sid = str(s.get("security_id","")).strip()
        if not sid:
            add("SECURITY_ID_MISSING","Security identity","CRITICAL","BLOCKED",
                "Security identifier is missing; screening cannot be completed.",
                remediation="Provide a stable security identifier.")
        elif sid in self.policy.blocked_security_ids:
            add("SECURITY_BLOCKED","Restricted security screening","CRITICAL","BLOCKED",
                "Security appears on the configured blocked list.",{"security_id":sid},
                "Do not proceed until an authorised policy owner resolves the restriction.")
        elif sid in self.policy.restricted_security_ids:
            add("SECURITY_RESTRICTED","Restricted security screening","HIGH","REVIEW",
                "Security is on the configured restricted list and requires specialist review.",{"security_id":sid},
                "Obtain documented compliance clearance.")
        elif self.policy.require_restricted_list_status and proposal.get("restricted_list_checked") is not True:
            add("RESTRICTED_LIST_UNVERIFIED","Restricted security screening","CRITICAL","BLOCKED",
                "Current restricted-list screening is not confirmed.",
                {"restricted_list_checked":proposal.get("restricted_list_checked")},
                "Perform approved screening and record the list version.")
        else:
            add("SECURITY_SCREEN_CLEAR","Restricted security screening","INFO","PASS",
                "No configured restriction found and screening is marked complete.",{"security_id":sid})

        if self.policy.require_risk_profile and not p.get("risk_category"):
            add("RISK_PROFILE_MISSING","Risk-profile alignment","CRITICAL","BLOCKED",
                "Risk category is missing; suitability alignment cannot be checked.",
                remediation="Attach verified client risk category and suitability assessment.")
        else:
            weight = self._num(t.get("post_trade_security_weight"))
            if weight is None or not 0 <= weight <= 1:
                add("POST_TRADE_WEIGHT_INVALID","Concentration control","HIGH","BLOCKED",
                    "Post-trade security weight is missing, invalid, or outside [0,1].",
                    {"post_trade_security_weight":t.get("post_trade_security_weight")},
                    "Calculate and supply a valid post-trade security weight.")
            elif weight > self.policy.max_single_security_weight:
                add("SECURITY_CONCENTRATION_EXCEEDED","Concentration control","HIGH","BLOCKED",
                    "Post-trade weight exceeds configured single-security limit.",
                    {"weight":weight,"limit":self.policy.max_single_security_weight},
                    "Rework the proposal to comply with internal concentration policy.")
            else:
                add("SECURITY_CONCENTRATION_WITHIN_LIMIT","Concentration control","INFO","PASS",
                    "Post-trade weight is within configured concentration limit.",
                    {"weight":weight,"limit":self.policy.max_single_security_weight})

        tax = str(proposal.get("tax_review_status","")).upper()
        if self.policy.require_tax_review_status and tax not in {"CLEARED","NOT_APPLICABLE"}:
            add("TAX_REVIEW_NOT_CLEARED","Tax review status","HIGH","BLOCKED",
                "Tax review is missing or not explicitly cleared.",{"tax_review_status":tax or None},
                "Obtain documented tax review or record NOT_APPLICABLE with rationale.")
        else:
            add("TAX_REVIEW_CLEARED","Tax review status","INFO","PASS",
                "Tax review is cleared or marked not applicable.",{"tax_review_status":tax})

        if self.policy.require_human_approval and proposal.get("human_approval_status") != "APPROVED":
            add("HUMAN_APPROVAL_REQUIRED","Human approval","HIGH","REVIEW",
                "Human approval is not recorded as APPROVED.",
                {"human_approval_status":proposal.get("human_approval_status")},
                "Obtain approval through the authorised approval workflow.")
        else:
            add("HUMAN_APPROVAL_PRESENT","Human approval","INFO","PASS","Human approval is marked APPROVED.")

        blocked = sum(x.status == "BLOCKED" for x in findings)
        review = sum(x.status == "REVIEW" for x in findings)
        passed = sum(x.status == "PASS" for x in findings)
        status = ComplianceStatus.BLOCKED if blocked else (ComplianceStatus.REVIEW if review else ComplianceStatus.PASS)
        eligible = status == ComplianceStatus.PASS and (
            not self.policy.require_human_approval or proposal.get("human_approval_status") == "APPROVED"
        )
        raw = json.dumps(proposal, sort_keys=True, default=str, separators=(",",":"))
        rid = hashlib.sha256(raw.encode()).hexdigest()[:16]
        return ComplianceReport(
            report_id=rid, portfolio_id=pid, status=status, findings=findings,
            checks_performed=len(findings), checks_passed=passed, checks_review=review,
            checks_blocked=blocked, execution_eligible=bool(eligible),
            execution_enabled=False,
            data_provenance=str(proposal.get("data_provenance","UNSPECIFIED")).upper(),
        )
