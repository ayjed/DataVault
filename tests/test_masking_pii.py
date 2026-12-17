from __future__ import annotations

from datavault.masking import pseudonymize_value, redact_secrets


def test_pseudonymize_and_redact_secrets() -> None:
    h1 = pseudonymize_value("user@example.com", salt="s1")
    h2 = pseudonymize_value("user@example.com", salt="s1")
    h3 = pseudonymize_value("user@example.com", salt="s2")
    assert h1 is not None and h1 == h2 and h1 != h3
    assert pseudonymize_value(None, salt="s1") is None

    rec = {"username": "alice", "API_Key": "secret-123", "password": None}
    redacted = redact_secrets(rec)
    assert redacted == {"username": "alice", "API_Key": "***", "password": None}
