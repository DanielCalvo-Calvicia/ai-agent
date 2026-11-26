"""
Writes the tree of each module into its document, `docs/architecture/engine.md`, `docs/architecture/session-runtime.md` and `docs/architecture/client-connection.md`, from the real files
(Q13-6 A, T-10.15; one document per module since T-12.22): every file of the `domain/`, `application/` and `infrastructure/` of the module with the first sentence of its docstring,
between marker lines. The text around the markers is written by hand; what is between them is never edited.

    python scripts/describe_layers.py            checks: lists the documents that differ from the files (exit 1 if any)
    python scripts/describe_layers.py --write    rewrites the sections between the markers

`tests/scripts/test_describe_layers.py` fails when a document differs from this output, so a file that is added, renamed or described differently shows up in the diff of the document.
"""
import ast
import os
import re
import sys
from typing import Dict, List, Optional

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

ROOT = ScriptPaths.root()
DOCUMENTS = {
    "engine": os.path.join("docs", "architecture", "engine.md"),
    "session_runtime": os.path.join("docs", "architecture", "session-runtime.md"),
    "client_connection": os.path.join("docs", "architecture", "client-connection.md"),
}
LAYERS_OF_A_MODULE = (
    "domain",
    "application",
    "infrastructure",
)   # the folders of a module that are drawn, when the module has them
INDENT = "    "
NAME_WIDTH = 44
SENTENCE_LIMIT = 150


# Used by: `main()`.
# Path: scripts/describe_layers.py
# Used for: writing the trees of `domain.md` and `application.md` from the real files.
class DescribeLayers:
    root: str

    def __init__(self, root: str = ROOT) -> None:
        self.root = root

    # -- the tree ----------------------------------------------------------------------------------------------------------------------

    @staticmethod
    def first_sentence(source: str) -> str:
        """The first sentence of the docstring of a file: of its first public class, else of the module."""
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return ""
        doc: Optional[str] = None
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                doc = ast.get_docstring(node)
                break
        doc = doc or ast.get_docstring(tree) or ""
        text = " ".join(doc.strip().split("\n\n")[0].split())
        match = re.search(r"[.!?](\s|$)", text)
        text = text[:match.end()].strip() if match else text
        if len(text) <= SENTENCE_LIMIT:
            return text
        return text[:SENTENCE_LIMIT - 3].rstrip() + "..."

    def lines_of(self, folder: str, depth: int = 0) -> List[str]:
        path = os.path.join(self.root, folder)
        lines: List[str] = []
        names = sorted(os.listdir(path))
        python_names = []
        for candidate_name in names:
            is_file = os.path.isfile(os.path.join(path, candidate_name))
            if is_file and candidate_name.endswith(".py") and candidate_name != "__init__.py":
                python_names.append(candidate_name)
        for name in python_names:
            with open(
                os.path.join(path, name),
                encoding="utf-8",
            ) as source_file:
                sentence = self.first_sentence(source_file.read())
            label = INDENT * depth + name
            if len(label) < NAME_WIDTH:
                lines.append((label.ljust(NAME_WIDTH) + " " + sentence).rstrip())
            else:
                lines.append(f"{label}  {sentence}".rstrip())
        folder_names = []
        for candidate_name in names:
            is_folder = os.path.isdir(os.path.join(path, candidate_name))
            if is_folder and candidate_name != "__pycache__":
                folder_names.append(candidate_name)
        for name in folder_names:
            lines.append(INDENT * depth + name + "/")
            lines += self.lines_of(
                os.path.join(folder, name),
                depth + 1,
            )
        return lines

    def tree(self, layer: str) -> str:
        """The tree of a module: its `domain/`, `application/` and `infrastructure/` folders, the ones it has."""
        blocks: List[str] = []
        for layer_folder in LAYERS_OF_A_MODULE:
            top = f"{layer}/{layer_folder}"
            if os.path.isdir(os.path.join(self.root, top)):
                blocks.append("\n".join([f"{top}/"] + self.lines_of(top, 1)) + "\n")
        return "".join(blocks)

    # -- the documents -----------------------------------------------------------------------------------------------------------------

    @staticmethod
    def markers(layer: str):
        return f"<!-- layers:begin {layer} -->", f"<!-- layers:end {layer} -->"

    def section(self, layer: str) -> str:
        begin, end = self.markers(layer)
        return f"{begin}\n```\n{self.tree(layer)}```\n{end}"

    def rewritten(self, text: str, layer: str) -> str:
        """The document with the text between the markers of `layer` replaced. Raises ValueError when a marker is missing."""
        begin, end = self.markers(layer)
        start, stop = text.find(begin), text.find(end)
        if start < 0 or stop < start:
            raise ValueError(f"the markers of {layer!r} are missing")
        return text[:start] + self.section(layer) + text[stop + len(end):]

    def document(self, layer: str) -> str:
        with open(
            os.path.join(self.root, DOCUMENTS[layer]),
            encoding="utf-8",
            newline="",
        ) as document_file:
            return document_file.read().replace("\r\n", "\n")

    def differs(self, layer: str) -> bool:
        return self.document(layer) != self.rewritten(
            self.document(layer),
            layer,
        )

    def write(self, layer: str) -> None:
        path = os.path.join(self.root, DOCUMENTS[layer])
        with open(path, encoding="utf-8", newline="") as document_file:
            if "\r\n" in document_file.read():
                newline = "\r\n"          # the line endings of the file are kept
            else:
                newline = "\n"
        text = self.rewritten(
            self.document(layer),
            layer,
        )          # worked out BEFORE the file is opened for writing (opening it empties it)
        with open(path, "w", encoding="utf-8", newline=newline) as document_file:
            document_file.write(text)


def main(argv: List[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    describe = DescribeLayers()
    if "--write" in argv:
        for layer in DOCUMENTS:
            describe.write(layer)
            print(f"written: {DOCUMENTS[layer]}")
        return 0
    different: Dict[str, bool] = {layer: describe.differs(layer) for layer in DOCUMENTS}
    for layer, is_different in different.items():
        print(f"{'differs' if is_different else 'ok'}: {DOCUMENTS[layer]}")
    if any(different.values()):
        print("run `python scripts/describe_layers.py --write`")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
