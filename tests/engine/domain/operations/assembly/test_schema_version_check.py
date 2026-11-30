"""T-10.9: the version of a file of the configuration (`_version_problem` of the old `config_snapshot.py`)."""
import pytest

from engine.domain.operations.assembly.schema_version_check import SchemaVersionCheck


def test_a_supported_version_is_fine():
    assert SchemaVersionCheck().problem("profiles", "special", {"schema_version": 1}) == ""


@pytest.mark.parametrize(
    "flow_dictionary",
    [
        {},
        {"schema_version": "1"},
        {"schema_version": 1.0},
        {"schema_version": True},
        {"schema_version": None},
    ],
)
def test_a_version_that_is_not_a_whole_number_is_refused(flow_dictionary):
    assert SchemaVersionCheck().problem(
        "flows",
        "fast",
        flow_dictionary,
    ) == "flows/fast.json has no integer schema_version"


@pytest.mark.parametrize("version", [0, 2, 99, -1])
def test_a_version_that_is_not_supported_says_which_are(version):
    assert SchemaVersionCheck().problem("model_sets", "proven", {"schema_version": version}) == (
        f"model_sets/proven.json: schema_version {version} is not supported (supported: 1)")
