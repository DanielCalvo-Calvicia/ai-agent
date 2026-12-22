import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName


@pytest.mark.parametrize(
    "text",
    [
        "chat",
        "dynamics_fast_triage",
        "movement",
        "v2",
    ],
)
def test_a_local_profile_name_accepts_lower_case_letters_digits_and_underscore(text):
    assert LocalProfileName(text).value == text


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Chat",
        "dynamics-fast",
        "_chat",
        "a b",
    ],
)
def test_a_local_profile_name_refuses_the_dash_and_anything_else(text):
    with pytest.raises(InvalidValue):
        LocalProfileName(text)
