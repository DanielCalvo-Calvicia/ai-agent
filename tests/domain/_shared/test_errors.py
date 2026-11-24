"""T-09.3: the errors of the domain (base_objects/_shared/errors)."""
import pytest

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.domain_error import DomainError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


def test_every_error_of_the_domain_is_a_domain_error():
    assert issubclass(InvalidValue, DomainError)
    assert issubclass(ConfigError, DomainError)
    assert issubclass(DomainError, Exception)


@pytest.mark.parametrize("error", [InvalidValue, ConfigError])
def test_the_errors_are_still_value_errors_so_old_callers_keep_working(error):
    assert issubclass(error, ValueError)
    with pytest.raises(ValueError, match="the message"):
        raise error("the message")


def test_a_caller_can_catch_every_error_of_the_domain_with_one_clause():
    for error in (InvalidValue("a value"), ConfigError("a file")):
        with pytest.raises(DomainError):
            raise error


def test_a_config_error_keeps_the_message_that_names_the_file():
    assert str(ConfigError("profiles/special.json has no integer schema_version")) == "profiles/special.json has no integer schema_version"


def test_the_two_errors_are_different_things():
    assert not issubclass(InvalidValue, ConfigError) and not issubclass(ConfigError, InvalidValue)
