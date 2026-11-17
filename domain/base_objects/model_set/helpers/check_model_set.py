from typing import Any, Mapping

from domain.base_objects._shared.errors.config_error import ConfigError
from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.model_set.model_set import ModelSet


def check_model_set(name: str, data: Mapping[str, Any]) -> ModelSet:
    """The model set of a file of `model_sets/`, or a ConfigError that names the file and says what is wrong with it: a list that is not
    a list or is empty, a model the catalog does not have, a model listed twice, a set with no entry.

    It cannot say that a key is not a step: the steps are above the model sets. Which names are steps is checked together with the
    profiles (operations/assembly).
    """
    try:
        return ModelSet.from_dict(data, name)
    except InvalidValue as error:
        raise ConfigError(f"model_sets/{name}.json: {error}") from None
