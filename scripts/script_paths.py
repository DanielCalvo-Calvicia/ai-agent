import os
import sys
from pathlib import Path


# Used by: `check_agent`, `main()`, `check_docs`, `check_layout`, `describe_class_usage`, `describe_layers`, `make_pack_package`, `model_tables`, `run_profile`.
# Path: scripts/check_agent.py, scripts/check_docs.py, scripts/check_layout.py, scripts/describe_class_usage.py, scripts/describe_layers.py,
# scripts/make_pack_package.py, scripts/model_tables.py, scripts/move_layout.py and 1 more files
# Used for: What every script does first: make the project importable, and the bundled `shared_logging` too when it is not installed in the venv (the
# application imports it; the wheel in `vendor/` is a pure-Python zip Python can import from).
class ScriptPaths:
    """What every script does first: make the project importable, and the bundled `shared_logging` too when it is not installed in the venv (the application imports it; the
    wheel in `vendor/` is a pure-Python zip Python can import from). The scripts open no file by a relative path and never change the working directory."""

    @staticmethod
    def root() -> str:
        return str(Path(__file__).resolve().parents[1])

    @staticmethod
    def install() -> str:
        os.environ.setdefault(
            "LOG_LEVEL",
            "WARNING",
        )          # a script prints its own result; the service's INFO lines would bury it (the environment still wins)
        root = ScriptPaths.root()
        if root not in sys.path:
            sys.path.insert(0, root)
        import importlib.util
        if importlib.util.find_spec("shared_logging") is None:
            wheel = next(
                iter(sorted(Path(root, "vendor").glob("shared_logging-*.whl"))),
                None,
            )
            if wheel is not None:
                sys.path.append(str(wheel))
        return root

    @staticmethod
    def load_env(root: str) -> None:
        """Reads `.env` (never overriding what the environment already says): the keys of the providers, for the scripts that call a real model."""
        from composition_root.config.project_paths import ProjectPaths
        ProjectPaths(root).install()
        os.environ.setdefault("PYTHONIOENCODING", "utf-8")
