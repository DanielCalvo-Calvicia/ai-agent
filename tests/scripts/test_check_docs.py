"""`scripts/check_docs.py` (T-10.17): the documents that describe the present name only paths that exist."""
from scripts.check_docs import DocPaths
from tests.scripts.helpers import script

check_docs = script("check_docs")


def test_every_path_the_documents_name_exists():
    problems = DocPaths().problems()
    assert problems == [], "\n".join(f"{document}:{number}: {token}" for document, number, token in problems)


def _tree(tmp_path, document):
    (tmp_path / "docs").mkdir()
    (tmp_path / "application").mkdir()
    (tmp_path / "application" / "real.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(document, encoding="utf-8")
    return DocPaths(str(tmp_path))


def test_a_path_that_does_not_exist_is_found_with_its_line(tmp_path):
    found = _tree(
        tmp_path,
        "# T\n\nIt is in `application/real.py` and in `application/runtime/old_runner.py`.\n",
    ).problems()
    assert found == [("README.md", 3, "application/runtime/old_runner.py")]


def test_a_line_that_says_it_is_gone_a_code_block_and_a_pattern_are_not_checked(tmp_path):
    document = "The file `application/support/x.py` was removed.\n\n```text\napplication/runtime/y.py\n```\n\nA pattern `application/<name>/z.py` and a model `openai/gpt-oss-120b` and a sibling `contracts/tests/e2e/a.py`.\n"
    assert _tree(tmp_path, document).problems() == []


def test_the_history_and_the_generated_documents_are_not_read(tmp_path):
    docs = _tree(tmp_path, "# T\n")
    for folder in ("tasks", "decisions", "models"):
        (tmp_path / "docs" / folder).mkdir()
        (tmp_path / "docs" / folder / "a.md").write_text(
            "`application/runtime/gone.py`\n",
            encoding="utf-8",
        )
    assert docs.problems() == [] and not any("tasks" in name for name in docs.documents())


def test_a_fragment_of_a_path_is_found_by_its_end_and_a_markdown_link_is_checked(tmp_path):
    docs = _tree(
        tmp_path,
        "A table about `application/` names `real.py` fragments: `application/real.py`, [the doc](docs/missing.md).\n",
    )
    assert [token for _, _, token in docs.problems()] == ["docs/missing.md"]


def test_main_prints_the_problems_and_returns_1(capsys, monkeypatch):
    def fake_problems(self):
        return [("README.md", 7, "application/runtime/x.py")]

    monkeypatch.setattr(
        check_docs.DocPaths,
        "problems",
        fake_problems,
    )
    assert check_docs.main() == 1
    assert "README.md:7: application/runtime/x.py" in capsys.readouterr().out
