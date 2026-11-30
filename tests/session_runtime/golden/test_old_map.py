"""The table of what became of every file of `old/` (T-10.19): complete while `old/` exists, and every place it names exists."""
import os

import pytest

from tests.session_runtime.golden import old_map

OLD_EXISTS = os.path.isdir(os.path.join(old_map.ROOT, "old"))


def test_the_table_names_only_places_that_exist():
    application_rows, test_rows = old_map.rows()
    assert len(application_rows) == 66 and len(test_rows) == 67
    gone = {}
    for table in (application_rows, test_rows):
        for old, cell in table.items():
            missing = old_map.missing_places(cell)
            if missing:
                gone[old] = missing
    assert gone == {}


def test_a_bare_name_is_looked_for_in_the_folders_of_the_other_paths_of_its_row_and_a_wrong_one_is_found():
    assert old_map.missing_places("`engine/application/assembly/agent_assembler.py`, `assembly_result.py`") == []
    assert old_map.missing_places("`engine/application/assembly/agent_assembler.py`, `nothing_here.py`") == ["nothing_here.py"]
    assert old_map.missing_places("`tests/does/not/exist.py`") == ["tests/does/not/exist.py"]


@pytest.mark.skipif(
    not OLD_EXISTS,
    reason="old/ is gone: the table was checked against its files before it was deleted",
)
def test_every_file_of_old_has_a_row():
    application_rows, test_rows = old_map.rows()
    application, tests = old_map.old_files()
    assert [name for name in application if name not in application_rows] == [] and [name for name in tests if name not in test_rows] == []
    assert len(application) == 66 and len(tests) == 67
