"""The schema tree of every pack under `packs/<pack>/schema/response/` is generated from each tree's full.schema.json (`scripts/split_schemas.py`). These tests keep it complete: a node
without its file, a file without its node, or a hand edit that drifted fails here (what reads the files is tested with the application)."""
import json
import os

import pytest

from tests.scripts.helpers import script

split_schemas = script("split_schemas")


def _every_tree():
    found = []
    for pack_name, response_dir in split_schemas.response_dirs().items():
        for tree in split_schemas.trees_of(response_dir):
            found.append((pack_name, response_dir, tree))
    return found


def _expected(response_dir, tree):
    with open(
        os.path.join(
            response_dir,
            tree,
            "full.schema.json",
        ),
        "r",
        encoding="utf-8",
    ) as schema_file:
        return split_schemas.expected_tree(json.load(schema_file))


@pytest.mark.parametrize(
    "pack_name, response_dir, tree",
    _every_tree(),
)
def test_every_node_has_its_file_and_every_file_has_its_node(pack_name, response_dir, tree):
    problems = split_schemas.differences(
        _expected(response_dir, tree),
        split_schemas._on_disk(response_dir, tree),
    )
    assert not problems, f"run `python scripts/split_schemas.py --write` ({pack_name}):\n" + "\n".join(problems)


def test_every_pack_has_the_trees_its_profiles_use():
    trees = {}
    for pack_name, response_dir, tree in _every_tree():
        trees.setdefault(pack_name, []).append(tree)
    assert trees == {
        "default": ["general"],
        "dynamics": ["general"],
        "robot": ["general", "motion", "expression"],
    }


def test_the_copies_of_a_tree_are_equal_in_every_pack_that_has_it():
    for tree in split_schemas.TREES:
        copies = []
        for pack_name, response_dir, found_tree in _every_tree():
            if found_tree == tree:
                copies.append(_expected(response_dir, tree))
        assert all(copy == copies[0] for copy in copies), tree


def test_the_three_trees_are_general_motion_and_expression():
    assert split_schemas.TREES == ("general", "motion", "expression")


def test_a_file_that_drifted_is_found():
    pack_name, response_dir, tree = _every_tree()[0]
    expected = _expected(response_dir, tree)
    on_disk = dict(split_schemas._on_disk(response_dir, tree))
    some = next(iter(on_disk))
    on_disk[some] = {"hand": "edited"}
    assert split_schemas.differences(expected, on_disk)


def test_the_script_is_not_run_when_it_is_imported_and_changes_nothing_in_check_mode():
    assert callable(split_schemas.main) and split_schemas.main([]) == 0
