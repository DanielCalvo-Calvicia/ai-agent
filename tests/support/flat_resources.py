"""The agent as ONE flat folder, the way `resources/` held it before the packs (ADR-025, T-15.6/T-15.7).

Many tests prove that the REAL definitions of the repository are valid and work together: every profile, flow, step, model set and server file, the prompts and the schemas. The
files now live in `packs/<pack>/`, each pack self-contained and some files copied in several packs on purpose. This builds, once, a folder with the old layout from them (the files
of every pack laid over each other, plus the global files of `resources/config/`), so those tests keep reading the real files without knowing where they are.

It is a view for the tests, never read by the service. Whether each pack is good on its own is checked by `tests/packs/`, which assembles every real pack as the service does. The
tests that still read this view are moved to the packs, one by one, by T-15.9.
"""
import hashlib
import pathlib
import shutil

PROJECT = pathlib.Path(__file__).resolve().parents[2]
PACKS = PROJECT / "packs"
GLOBAL_RESOURCES = PROJECT / "resources"
FLAT_ROOT = PROJECT / "tests" / "output" / "flat_root"       # `tests/output/` is ignored by git; a script run with `--root` on it sees the old flat layout
FLAT_RESOURCES = FLAT_ROOT / "resources"
STAMP = "stamp.txt"


def _files() -> list:
    files = []
    for root in (PACKS, GLOBAL_RESOURCES):
        for path in sorted(root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                files.append(path)
    return files


def _stamp(files: list) -> str:
    digest = hashlib.sha256()
    for path in files:
        relative_path = path.relative_to(PROJECT).as_posix()
        digest.update(relative_path.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def build() -> pathlib.Path:
    """The flat folder, built again only when a file of the packs or of `resources/` changed."""
    files = _files()
    stamp = _stamp(files)
    stamp_file = FLAT_RESOURCES / STAMP
    if stamp_file.is_file() and stamp_file.read_text(encoding="utf-8") == stamp:
        return FLAT_RESOURCES
    if FLAT_RESOURCES.exists():
        shutil.rmtree(FLAT_RESOURCES)
    FLAT_RESOURCES.mkdir(parents=True)
    for pack in sorted(PACKS.iterdir()):
        if not pack.is_dir() or pack.name.startswith(("_", ".")):
            continue
        for path in sorted(pack.rglob("*")):
            if path.is_file() and path.name != "pack.json" and "__pycache__" not in path.parts:
                target = FLAT_RESOURCES / path.relative_to(pack)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
    for path in sorted(GLOBAL_RESOURCES.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            target = FLAT_RESOURCES / path.relative_to(GLOBAL_RESOURCES)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    stamp_file.write_text(stamp, encoding="utf-8")
    return FLAT_RESOURCES


RESOURCES_VIEW = build()
