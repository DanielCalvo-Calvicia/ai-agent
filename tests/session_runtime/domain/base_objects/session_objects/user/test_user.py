"""T-09.3: the user (base_objects/user). Only invented values: no real name or address in a test."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.user import User
from session_runtime.domain.base_objects.session_objects.user.value_objects.email import Email
from session_runtime.domain.base_objects.session_objects.user.value_objects.username import Username


class TestUsername:
    def test_a_name_is_kept_as_it_was_given(self):
        assert Username("test_user").value == "test_user" and str(Username("test_user")) == "test_user"

    @pytest.mark.parametrize("blank_name", ["", " ", "\t\n", None, 3])
    def test_a_blank_or_not_text_name_is_refused(self, blank_name):
        with pytest.raises(InvalidValue):
            Username(blank_name)

    def test_it_is_a_value_error_too(self):
        with pytest.raises(ValueError):
            Username("")

    def test_its_repr_never_shows_the_name(self):
        assert "test_user" not in repr(Username("test_user"))

    def test_it_is_immutable_and_compares_by_value(self):
        assert Username("a") == Username("a") and hash(Username("a")) == hash(Username("a"))
        with pytest.raises(dataclasses.FrozenInstanceError):
            Username("a").value = "b"


class TestEmail:
    @pytest.mark.parametrize(
        "text",
        ["name@example.test", "a@b", "first.last+tag@sub.example.test"],
    )
    def test_what_has_the_shape_of_an_address_is_plausible(self, text):
        assert Email(text).value == text

    @pytest.mark.parametrize(
        "text",
        [
            "",
            "name",
            "@example.test",
            "name@",
            "name@@example.test",
            "a@b@c",
            "na me@example.test",
            "name@exa mple.test",
            "name@example.test ",
            " name@example.test",
        ],
    )
    def test_what_is_obviously_wrong_is_not(self, text):
        with pytest.raises(InvalidValue):
            Email(text)


    def test_a_plausible_address_is_kept(self):
        assert Email("name@example.test").value == "name@example.test" and str(Email("name@example.test")) == "name@example.test"

    @pytest.mark.parametrize("wrong_address", ["", "name", "a b@c.d", None, 5])
    def test_a_wrong_address_is_refused(self, wrong_address):
        with pytest.raises(InvalidValue):
            Email(wrong_address)

    def test_its_repr_never_shows_the_address(self):
        assert "name@example.test" not in repr(Email("name@example.test"))


class TestUser:
    def test_a_user_with_a_name_and_an_address(self):
        user = User.of("test_user", "name@example.test")
        assert user.username == Username("test_user") and user.email == Email("name@example.test")

    def test_the_address_is_optional(self):
        assert User.of("test_user").email is None
        assert User(Username("test_user")).email is None

    @pytest.mark.parametrize("blank", ["", "   ", None])
    def test_a_blank_address_counts_as_no_address(self, blank):
        assert User.of("test_user", blank).email is None

    def test_a_wrong_address_is_refused_when_the_user_is_made(self):
        with pytest.raises(InvalidValue):
            User.of("test_user", "not an address")

    def test_a_blank_name_is_refused(self):
        with pytest.raises(InvalidValue):
            User.of("  ", "name@example.test")

    def test_the_repr_of_a_user_shows_neither_the_name_nor_the_address(self):
        text = repr(User.of("test_user", "name@example.test"))
        assert "test_user" not in text and "name@example.test" not in text

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            User.of("test_user").email = Email("name@example.test")
