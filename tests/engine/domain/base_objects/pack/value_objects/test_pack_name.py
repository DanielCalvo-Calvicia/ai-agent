import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.pack_name import DEFAULT_PACK
from engine.domain.base_objects.pack.value_objects.pack_name import PackName


@pytest.mark.parametrize(
    "text",
    [
        "default",
        "dynamics",
        "robot",
        "my_pack",
        "pack2",
        "2fast",
    ],
)
def test_a_pack_name_accepts_lower_case_letters_digits_and_underscore(text):
    assert PackName(text).value == text


@pytest.mark.parametrize(
    "text",
    [
        "",
        "  ",
        "My",
        "my-pack",
        "_pack",
        "pack name",
        "pack.json",
        "pack/other",
    ],
)
def test_a_pack_name_refuses_anything_else(text):
    with pytest.raises(InvalidValue):
        PackName(text)


def test_a_pack_name_is_not_a_text():
    with pytest.raises(InvalidValue):
        PackName(7)


def test_only_the_name_default_is_the_default_pack():
    assert DEFAULT_PACK == "default"
    assert PackName("default").is_default is True
    assert PackName("dynamics").is_default is False
