import os
import sys

from dotenv import load_dotenv


# Used by: `create_app()`, `main`; the tests also use it.
# Path: composition_root/create_app.py, composition_root/main.py
# Used for: Where the project is, and its `.env`.
class ProjectPaths:
    """Where the project is, and its `.env`. Prompts, schemas and MCP files are opened through `FileResources(root)` with paths from the root, so nothing changes the working
    directory (the old `main.py` did `os.chdir`)."""

    root: str

    def __init__(self, root: str = "") -> None:
        if root:
            self.root = os.path.abspath(root)
        else:
            self.root = os.path.abspath(os.path.join(
                os.path.dirname(__file__),
                "..",
            ))

    def install(self) -> "ProjectPaths":
        """Makes the project importable when `main.py` is run as a script, and reads `.env` (never committed). A variable already set in the environment wins."""
        if self.root not in sys.path:
            sys.path.insert(0, self.root)
        load_dotenv(
            os.path.join(self.root, ".env"),
            override=False,
        )
        return self
