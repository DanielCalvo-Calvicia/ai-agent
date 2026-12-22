import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName
from engine.domain.base_objects.pack.value_objects.pack_name import PackName
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName


def test_the_public_name_is_the_pack_a_dash_and_the_local_name():
    public_name = ProfileName.of_pack(
        PackName("dynamics"),
        LocalProfileName("dynamics_fast"),
    )
    assert public_name.value == "dynamics-dynamics_fast"


def test_the_public_name_splits_back_into_its_pack_and_its_local_name():
    public_name = ProfileName("dynamics-dynamics_fast")
    assert public_name.pack.value == "dynamics"
    assert public_name.local.value == "dynamics_fast"


def test_the_name_splits_at_the_first_dash():
    public_name = ProfileName("robot-a-b")
    assert public_name.pack.value == "robot"
    with pytest.raises(InvalidValue):
        public_name.local


def test_a_name_with_no_dash_has_no_pack():
    with pytest.raises(InvalidValue):
        ProfileName("chat").pack
    with pytest.raises(InvalidValue):
        ProfileName("chat").local


def test_the_name_default_is_still_the_default_profile_until_the_requests_change():
    assert ProfileName("default").is_default is True
    assert ProfileName("default-default").is_default is False
