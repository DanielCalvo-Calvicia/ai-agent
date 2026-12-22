import os
import sys

from dotenv import load_dotenv


# Used by: `PlatformContainer`, `create_app()`, `main`; the tests also use it.
# Path: composition_root/containers/engine/platform_container.py, composition_root/containers/service_container.py, composition_root/main.py
# Used for: Where the project is, its `.env` and its `resources/` (profiles, flows, step declarations, model sets, MCP files, prompts, schemas and config).
class ProjectPaths:
    """Where the project is, its `.env` and its `resources/` (profiles, flows, step declarations, model sets, MCP files, prompts, schemas and config). The files of `resources/`
    are opened through `FileResources(resources_root)` with paths from there, so nothing changes the working directory (the old `main.py` did `os.chdir`)."""

    root: str
    resources_root: str
    packs_root: str

    def __init__(self, root: str = "") -> None:
        if root:
            self.root = os.path.abspath(root)
        else:
            self.root = os.path.abspath(os.path.join(
                os.path.dirname(__file__),
                "..",
                "..",
            ))
        self.resources_root = os.path.join(self.root, "resources")
        self.packs_root = os.path.join(self.root, "packs")

    def install(self) -> "ProjectPaths":
        """Makes the project importable when `main.py` is run as a script, and reads `.env` (never committed). A variable already set in the environment wins."""
        if self.root not in sys.path:
            sys.path.insert(0, self.root)
        load_dotenv(
            os.path.join(self.root, ".env"),
            override=False,
        )
        return self
