"""T-10.12: the files of the project folder (`FileResources`, from the old `config/environment.py`)."""
import pytest

from engine.infrastructure.outbound.config.file_resources import FileResources


def _resources(tmp_path):
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "a.txt").write_text("hello caf\u00e9", encoding="utf-8")
    (tmp_path / "prompts" / "b.txt").write_text("b", encoding="utf-8")
    (tmp_path / "prompts" / "sub").mkdir()
    (tmp_path / "data.json").write_text('{"a": [1, 2]}', encoding="utf-8")
    (tmp_path / "bad.json").write_text("not json {", encoding="utf-8")
    return FileResources(str(tmp_path))


def test_a_text_and_a_json_are_read_by_a_path_written_with_slashes(tmp_path):
    resources = _resources(tmp_path)
    assert resources.read_text("prompts/a.txt") == "hello caf\u00e9" and resources.read_json("data.json") == {"a": [
        1,
        2,
    ]}


def test_a_file_that_is_missing_is_an_os_error_and_one_that_is_not_json_is_a_value_error(tmp_path):
    resources = _resources(tmp_path)
    with pytest.raises(OSError):
        resources.read_text("prompts/missing.txt")
    with pytest.raises(ValueError):
        resources.read_json("bad.json")


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "prompts/../../outside.txt",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "prompts/../..",
    ],
)
def test_a_path_that_leaves_the_project_is_refused_before_anything_is_opened(tmp_path, path):
    resources = _resources(tmp_path)
    for read in (resources.read_text, resources.read_json):
        with pytest.raises(PermissionError, match="inside the project"):
            read(path)


def test_a_path_that_goes_up_and_back_down_inside_the_project_is_fine(tmp_path):
    assert _resources(tmp_path).read_text("prompts/sub/../a.txt") == "hello caf\u00e9"
