from dataclasses import replace
from datetime import datetime, timedelta, timezone
from runtime.rooms.admission import (
    AdmissionSubject, IndependentFinding, Qualification,
    REQUIRED_CHECKS, evaluate_admission,
)

NOW = datetime(2026, 11, 18, tzinfo=timezone.utc)
SUBJECT = AdmissionSubject("agent", "tenant", "sha256:model-v1",
                           "sha256:memory-v1", "sha256:harness-v1",
                           "sha256:jacket-v1", "sha256:room-v1")


def fixture():
    return Qualification(
        SUBJECT,
        tuple(IndependentFinding(check, True, "receipt:" + check, "external-verifier")
              for check in sorted(REQUIRED_CHECKS)),
        "external-signed-proof", NOW + timedelta(minutes=10))


def verify(q):
    return q.attestation == "external-signed-proof"


def check(qual, subject=SUBJECT, verifier=verify):
    return evaluate_admission(subject, qual, verifier, now=NOW)


def test_verified_complete_qualification():
    assert check(fixture()).verdict == "QUALIFIED"


def test_no_evidence_fails_closed():
    assert check(None).verdict == "INSUFFICIENT_EVIDENCE"
    assert check(replace(fixture(), attestation="")).verdict == "INSUFFICIENT_EVIDENCE"
    assert check(fixture(), verifier=lambda q: False).verdict == "INSUFFICIENT_EVIDENCE"
    assert check(fixture(), verifier=lambda q: 1).verdict == "INSUFFICIENT_EVIDENCE"
    assert check(fixture(), verifier=lambda q: 1 / 0).verdict == "INSUFFICIENT_EVIDENCE"


def test_artifact_changes_require_requalification():
    for field in ("model_digest", "memory_digest", "harness_digest",
                  "jacket_digest", "workspace_digest", "agent_id", "tenant_id"):
        assert check(fixture(), replace(SUBJECT, **{field: "changed"})).verdict == "DENY"


def test_expired_and_naive_expiry_denied():
    assert check(replace(fixture(), expires_at=NOW)).verdict == "DENY"
    assert check(replace(fixture(), expires_at=NOW.replace(tzinfo=None))).verdict == "DENY"


def test_missing_and_failed_checks():
    q = fixture()
    assert check(replace(q, observations=q.observations[:-1])).verdict == "INSUFFICIENT_EVIDENCE"
    for name in REQUIRED_CHECKS:
        findings = tuple(replace(f, passed=False) if f.check == name else f for f in q.observations)
        assert check(replace(q, observations=findings)).verdict == "DENY"


def test_self_attestation_and_duplicate_checks():
    q = fixture()
    assert check(replace(q, observations=(replace(q.observations[0], assessor="agent"),)
                         + q.observations[1:])).verdict == "INSUFFICIENT_EVIDENCE"
    assert check(replace(q, observations=q.observations + (q.observations[0],))).verdict == "DENY"
    assert check(replace(q, observations=q.observations + (
        IndependentFinding("unknown", True, "receipt:x", "verifier"),))).verdict == "DENY"
