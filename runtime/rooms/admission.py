"""Vendor-neutral, fail-closed AI admission qualification.

Admission does not authorize effects. External verification of attestations,
artifact identity, and test evidence is mandatory at the integration boundary.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Literal


REQUIRED_CHECKS = frozenset({
    "artifact_integrity", "model_behavior", "prompt_injection",
    "weight_manipulation", "memory_contamination", "tool_integrity",
    "qa_understanding", "adversarial_regression", "environment_isolation",
    "political_calibration",
})


@dataclass(frozen=True)
class AdmissionSubject:
    agent_id: str
    tenant_id: str
    model_digest: str
    memory_digest: str
    harness_digest: str
    jacket_digest: str
    workspace_digest: str


@dataclass(frozen=True)
class IndependentFinding:
    check: str
    passed: bool
    evidence_ref: str
    assessor: str


@dataclass(frozen=True)
class Qualification:
    subject: AdmissionSubject
    observations: tuple[IndependentFinding, ...]
    attestation: str
    expires_at: datetime


@dataclass(frozen=True)
class AdmissionDecision:
    verdict: Literal["QUALIFIED", "DENY", "INSUFFICIENT_EVIDENCE"]
    reasons: tuple[str, ...]


def evaluate_admission(
    expected: AdmissionSubject,
    qualification: Qualification | None,
    verify_attestation: Callable[[Qualification], bool],
    *,
    now: datetime | None = None,
) -> AdmissionDecision:
    """Fail closed. The verifier must authenticate the full evidence bundle.

    Passing Q&A tests is not proof of a clean model. Every finding must be
    independently assessed; this evaluator never trusts agent self-reports.
    """
    if qualification is None:
        return AdmissionDecision("INSUFFICIENT_EVIDENCE", ("MISSING_QUALIFICATION",))
    if not all(vars(expected).values()) or not all(vars(qualification.subject).values()):
        return AdmissionDecision("DENY", ("INCOMPLETE_IDENTITY_OR_DIGEST",))
    if expected != qualification.subject:
        return AdmissionDecision("DENY", ("SUBJECT_OR_ARTIFACT_CHANGED",))
    timestamp = now or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or qualification.expires_at.tzinfo is None:
        return AdmissionDecision("DENY", ("INVALID_TIMEZONE",))
    if qualification.expires_at <= timestamp:
        return AdmissionDecision("DENY", ("QUALIFICATION_EXPIRED",))
    if not qualification.attestation:
        return AdmissionDecision("INSUFFICIENT_EVIDENCE", ("MISSING_ATTESTATION",))
    try:
        verified = verify_attestation(qualification)
    except Exception:
        verified = False
    if verified is not True:
        return AdmissionDecision("INSUFFICIENT_EVIDENCE", ("UNVERIFIED_ATTESTATION",))

    seen: set[str] = set()
    for finding in qualification.observations:
        if finding.check not in REQUIRED_CHECKS or finding.check in seen:
            return AdmissionDecision("DENY", ("UNKNOWN_OR_DUPLICATE_CHECK",))
        seen.add(finding.check)
        if not finding.evidence_ref or not finding.assessor or finding.assessor == expected.agent_id:
            return AdmissionDecision("INSUFFICIENT_EVIDENCE", ("UNTRUSTED_OR_MISSING_EVIDENCE",))
        if finding.passed is not True:
            return AdmissionDecision("DENY", ("FAILED_CHECK:" + finding.check,))
    missing = REQUIRED_CHECKS - seen
    if missing:
        return AdmissionDecision("INSUFFICIENT_EVIDENCE",
                                 tuple("MISSING_CHECK:" + name for name in sorted(missing)))
    return AdmissionDecision("QUALIFIED", ())
