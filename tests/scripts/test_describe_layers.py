"""`scripts/describe_layers.py` (Q13-6 A, T-12.22): the tree of each module, in `engine.md`, `session-runtime.md` and `client-connection.md`, is generated from the real files; a test fails when a document differs from its output."""
import os
import shutil

import pytest

from tests.support.assembly import ROOT
from tests.scripts.helpers import script

describe = script("describe_layers")


MODULES = ["engine", "session_runtime", "client_connection"]


def tops_of(module):
    """The folders of a module that are drawn: its `domain/`, `application/` and `infrastructure/`, the ones it has."""
    tops = []
    for layer_folder in describe.LAYERS_OF_A_MODULE:
        top = f"{module}/{layer_folder}"
        if os.path.isdir(os.path.join(ROOT, top)):
            tops.append(top)
    return tops


@pytest.mark.parametrize("layer", MODULES)
def test_the_document_is_what_the_script_writes_from_the_files(layer):
    assert not describe.DescribeLayers().differs(layer), "run: windows\\Scripts\\python.exe scripts\\describe_layers.py --write"


@pytest.mark.parametrize("layer", MODULES)
def test_every_file_of_the_layer_is_in_its_tree_and_most_have_a_sentence(layer):
    tree = describe.DescribeLayers().tree(layer)
    files = []
    for top in tops_of(layer):
        for _, _, names in os.walk(os.path.join(ROOT, top)):
            for file_name in names:
                if file_name.endswith(".py") and file_name != "__init__.py":
                    files.append(file_name)
    assert all(name in tree for name in files) and tree.startswith(f"{tops_of(layer)[0]}/\n")
    described = [tree_line for tree_line in tree.splitlines() if ".py" in tree_line and tree_line.split(
        ".py",
        1,
    )[1].strip()]
    assert len(described) >= len(files) * 0.8          # most files say what they are; the ones with no docstring are listed with no sentence


def test_the_first_sentence_is_the_one_of_the_first_public_class_else_of_the_module():
    first = describe.DescribeLayers.first_sentence
    assert first('"""A module."""\nclass _Hidden:\n    """No."""\nclass Shown:\n    """The class does this. And more."""\n') == "The class does this."
    assert first('"""The module does this. And more."""\nx = 1\n') == "The module does this."
    assert first("x = 1\n") == "" and first("def broken(:\n") == ""
    assert first('"""One\ntwo lines\n\nsecond paragraph."""\n') == "One two lines"
    assert first('"""' + "word " * 80 + '"""\n').endswith("...") and len(first('"""' + "word " * 80 + '"""\n')) <= 150


def test_rewriting_replaces_only_what_is_between_the_markers():
    layers_description = describe.DescribeLayers()
    begin, end = layers_description.markers("engine")
    text = f"before\n{begin}\nold stuff\n{end}\nafter\n"
    out = layers_description.rewritten(text, "engine")
    assert out.startswith("before\n") and out.endswith("\nafter\n") and "old stuff" not in out and out.count(begin) == 1 and "domain/" in out
    assert layers_description.rewritten(out, "engine") == out


def test_a_document_without_its_markers_is_refused():
    with pytest.raises(ValueError, match="markers"):
        describe.DescribeLayers().rewritten("no markers here", "engine")


def test_writing_never_empties_the_document_and_keeps_its_line_endings(tmp_path):
    for name, newline in (("engine", "\r\n"), ("session_runtime", "\n")):
        folder = tmp_path / tops_of(name)[0]
        shutil.copytree(
            os.path.join(
                ROOT,
                tops_of(name)[0],
            ),
            folder,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        (tmp_path / "docs" / "architecture").mkdir(parents=True, exist_ok=True)
        begin, end = describe.DescribeLayers.markers(name)
        doc = tmp_path / describe.DOCUMENTS[name]
        doc.write_bytes(f"# T\n{begin}\nold\n{end}\nkeep me\n".replace(
            "\n",
            newline,
        ).encode("utf-8"))
        layers_description = describe.DescribeLayers(str(tmp_path))
        assert layers_description.differs(name)
        layers_description.write(name)
        raw = doc.read_bytes().decode("utf-8")
        assert "keep me" in raw and "STALE-TEXT" not in raw and not layers_description.differs(name)
        assert ("\r\n" in raw) == (newline == "\r\n") and (newline == "\r\n" or "\r" not in raw)


def test_a_failed_rewrite_leaves_the_document_as_it_was(tmp_path):
    shutil.copytree(
        os.path.join(
            ROOT,
            tops_of("engine")[0],
        ),
        tmp_path / tops_of("engine")[0],
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (tmp_path / "docs" / "architecture").mkdir(parents=True)
    doc = tmp_path / describe.DOCUMENTS["engine"]
    doc.write_text("no markers, but important text", encoding="utf-8")
    with pytest.raises(ValueError):
        describe.DescribeLayers(str(tmp_path)).write("engine")
    assert doc.read_text(encoding="utf-8") == "no markers, but important text"


def test_main_checks_by_default_and_the_documents_are_ok(capsys):
    assert describe.main([]) == 0
    assert capsys.readouterr().out.count("ok:") == 3
