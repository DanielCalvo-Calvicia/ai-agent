"""T-09.3: the plain data of the configuration (base_objects/_shared/value_objects: Loaded and ConfigSnapshot)."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.value_objects.config_snapshot import ConfigSnapshot
from engine.domain.base_objects._shared.value_objects.loaded import Loaded


class TestLoaded:
    def test_an_empty_one_has_nothing(self):
        loaded = Loaded()
        assert loaded.items == {} and loaded.errors == {}

    def test_it_keeps_the_files_and_the_reasons(self):
        loaded = Loaded(
            items={"special": {"schema_version": 1}},
            errors={"broken": "invalid JSON at line 3"},
        )
        assert loaded.items["special"] == {"schema_version": 1}
        assert loaded.errors["broken"] == "invalid JSON at line 3"

    def test_two_of_them_do_not_share_their_dictionaries(self):
        first, second = Loaded(), Loaded()
        first.items["a"] = {}
        assert second.items == {}


class TestConfigSnapshot:
    def test_an_empty_one_is_valid_and_has_no_error(self):
        snapshot = ConfigSnapshot()
        assert snapshot.profiles == {} and snapshot.flows == {} and snapshot.step_defs == {}
        assert snapshot.model_sets == {} and snapshot.state_fields == {}
        assert not snapshot.has_errors() and snapshot.first_error() is None

    def test_it_keeps_every_kind_of_file_as_the_files_are(self):
        snapshot = ConfigSnapshot(
            profiles={"p": {"a": 1}},
            flows={"f": {}},
            step_defs={"s": {}},
            model_sets={"m": {}},
            state_fields={"intent": {}},
        )
        assert snapshot.profiles["p"] == {"a": 1} and snapshot.state_fields == {"intent": {}}

    def test_the_first_error_is_the_first_that_was_recorded(self):
        snapshot = ConfigSnapshot(errors={
            "profiles/a": "first problem",
            "flows/b": "second problem",
        })
        assert snapshot.has_errors()
        assert snapshot.first_error() == "first problem"

    def test_it_is_immutable(self):
        snapshot = ConfigSnapshot()
        with pytest.raises(dataclasses.FrozenInstanceError):
            snapshot.profiles = {"x": {}}

    def test_two_of_them_do_not_share_their_dictionaries(self):
        assert ConfigSnapshot().profiles is not ConfigSnapshot().profiles
