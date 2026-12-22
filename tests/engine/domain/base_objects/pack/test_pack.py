import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.pack import Pack
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName
from engine.domain.base_objects.pack.value_objects.pack_name import PackName


def test_a_pack_with_no_pack_json_needs_no_variable():
    pack = Pack.from_dict(
        PackName("default"),
        {},
    )
    assert len(pack.requires_env) == 0
    assert pack.profiles == ()
    assert pack.is_default is True


def test_a_pack_reads_the_variables_it_needs_from_its_pack_json():
    pack = Pack.from_dict(
        PackName("dynamics"),
        {"requires_env": ["DYNAMICS_MCP_URL"]},
    )
    assert pack.requires_env.values == ("DYNAMICS_MCP_URL",)
    assert pack.is_default is False


def test_an_unknown_key_of_pack_json_is_a_typo_and_is_refused():
    with pytest.raises(InvalidValue):
        Pack.from_dict(
            PackName("dynamics"),
            {"requires_envs": []},
        )


def test_pack_json_must_be_an_object():
    with pytest.raises(InvalidValue):
        Pack.from_dict(
            PackName("dynamics"),
            ["DYNAMICS_MCP_URL"],
        )


def test_a_text_is_not_a_list_of_variables():
    with pytest.raises(InvalidValue):
        Pack.from_dict(
            PackName("dynamics"),
            {"requires_env": "DYNAMICS_MCP_URL"},
        )


def test_the_profiles_of_a_pack_are_listed_by_their_name_inside_it():
    pack = Pack.from_dict(
        PackName("dynamics"),
        {},
        profiles=(
            LocalProfileName("dynamics"),
            LocalProfileName("special"),
        ),
    )
    assert [profile.value for profile in pack.profiles] == ["dynamics", "special"]


def test_a_profile_listed_twice_is_refused():
    with pytest.raises(InvalidValue):
        Pack(
            name=PackName("dynamics"),
            profiles=(
                LocalProfileName("special"),
                LocalProfileName("special"),
            ),
        )
