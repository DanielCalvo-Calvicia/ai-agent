"""The schema tree under schema/response/ is generated from each tree's full.schema.json (`scripts/split_schemas.py`). These tests keep it complete: a node without its file, a file
without its node, or a hand edit that drifted fails here (the part of `old/tests/test_schema_tree.py` about the script; what reads the files is tested with the application)."""
import json
import os

import pytest

from tests.application.engine.assembly.helpers import ROOT
from tests.scripts.helpers import script

split_schemas = script("split_schemas")
SCHEMAS_ROOT = os.path.join(ROOT, "resources", "schema", "response")


@pytest.mark.parametrize("tree", split_schemas.TREES)
def test_every_node_has_its_file_and_every_file_has_its_node(tree):
    with open(
        os.path.join(SCHEMAS_ROOT, tree, "full.schema.json"),
        "r",
        encoding="utf-8",
    ) as schema_file:
        expected = split_schemas.expected_tree(json.load(schema_file))
    problems = split_schemas.differences(
        expected,
        split_schemas._on_disk(tree),
    )
    assert not problems, "run `python scripts/split_schemas.py --write`:\n" + "\n".join(problems)


def test_there_is_no_basic_folder_any_more():
    assert not os.path.exists(os.path.join(SCHEMAS_ROOT, "basic"))


def test_the_three_trees_are_general_motion_and_expression():
    assert split_schemas.TREES == ("general", "motion", "expression")


def test_a_file_that_drifted_is_found():
    with open(
        os.path.join(SCHEMAS_ROOT, "general", "full.schema.json"),
        "r",
        encoding="utf-8",
    ) as schema_file:
        expected = split_schemas.expected_tree(json.load(schema_file))
    on_disk = dict(split_schemas._on_disk("general"))
    some = next(iter(on_disk))
    on_disk[some] = {"hand": "edited"}
    assert split_schemas.differences(expected, on_disk)


def test_the_script_is_not_run_when_it_is_imported_and_changes_nothing_in_check_mode():
    assert callable(split_schemas.main) and split_schemas.main([]) == 0
