"""T-10.11: which profile a request may run (the access cases of `old/tests/test_profile_api.py`)."""
import pytest

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.selector import profile_gate
from session_runtime.application.selector.profile_gate import ProfileGate
from tests.application.engine.session.helpers import CONFIG, TOKEN


class _Logger:
    lines: list

    def __init__(self):
        self.lines = []

    def warning(self, message, **fields):
        self.lines.append((message, fields))


def _gate(monkeypatch=None):
    logger = _Logger()
    if monkeypatch is not None:
        monkeypatch.setattr(profile_gate, "logger", logger)
    return ProfileGate(CONFIG), logger


def _request(profile=None, token=None):
    return MessageReceivedRequestDTO(
        user_id="user-1",
        session_id="s",
        message="m",
        profile=profile,
        token=token,
    )


def test_a_request_with_no_profile_runs_default_with_no_token():
    assert _gate()[0].profile_for(_request()).name.value == "default"


def test_default_asked_by_name_needs_no_token_either():
    assert _gate()[0].profile_for(_request("default")).name.value == "default"


def test_a_profile_with_the_right_token_is_granted():
    assert _gate()[0].profile_for(_request("protected", TOKEN)).name.value == "protected"


@pytest.mark.parametrize(
    "name, token",
    [
        ("protected", None),
        ("protected", ""),
        ("protected", "wrong"),
        ("nobody", TOKEN),
        ("special", "wrong"),
        ("Protected", TOKEN),
        ("bad name!", TOKEN),
        ("", TOKEN),
    ],
)
def test_a_missing_or_wrong_token_an_unknown_profile_and_a_name_that_is_not_one_are_all_refused(name, token):
    assert _gate()[0].profile_for(_request(name, token)) is None


def test_the_reason_is_only_in_the_log_and_never_holds_the_token(monkeypatch):
    gate, logger = _gate(monkeypatch)
    gate.profile_for(_request("protected", "wrong-token-value"))
    gate.profile_for(_request("protected", None))
    gate.profile_for(_request("nobody", "another-secret"))
    assert [fields["reason"] for _, fields in logger.lines] == [
        "wrong_token",
        "no_token",
        "unknown_or_disabled_profile",
    ]
    assert "wrong-token-value" not in str(logger.lines) and "another-secret" not in str(logger.lines)


def test_a_name_that_could_hold_anything_is_not_logged(monkeypatch):
    gate, logger = _gate(monkeypatch)
    gate.profile_for(_request("x" * 10 + "\nINJECTED line", TOKEN))
    assert logger.lines == [(
        "Profile refused",
        {"profile": "<not a name>", "reason": "unknown_or_disabled_profile"},
    )]


def test_a_disabled_profile_is_refused_like_an_unknown_one():
    import dataclasses
    config = dataclasses.replace(
        CONFIG,
        profiles={name: known_profile for name, known_profile in CONFIG.profiles.items() if name != "chat"},
    )
    assert ProfileGate(config).profile_for(_request("chat", "any")) is None
