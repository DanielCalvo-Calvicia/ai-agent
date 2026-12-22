"""The agent as ONE flat folder, the way `resources/` held it before the packs (ADR-025, T-15.6/T-15.7).

Many tests prove that the REAL definitions of the repository are valid and work together: every profile, flow, step, model set and server file, the prompts and the schemas. The
files now live in `packs/<pack>/`, each pack self-contained and some files copied in several packs on purpose. This builds, once, a folder with the old layout from them (the files
of every pack laid over each other, plus the global files of `resources/config/`), so those tests keep reading the real files without knowing where they are.

It is a view for the tests, never read by the service. Whether each pack is good on its own is checked by `tests/packs/`, which assembles every real pack as the service does. The
tests that still read this view are moved to the packs, one by one, by T-15.9.
"""
import hashlib
import json
import pathlib
import shutil

PROJECT = pathlib.Path(__file__).resolve().parents[2]
PACKS = PROJECT / "packs"
GLOBAL_RESOURCES = PROJECT / "resources"
FLAT_ROOT = PROJECT / "tests" / "output" / "flat_root"       # `tests/output/` is ignored by git; a script run with `--root` on it sees the old flat layout
FLAT_RESOURCES = FLAT_ROOT / "resources"
STAMP = "stamp.txt"
STATE_FIELDS = pathlib.Path("config") / "state_fields.json"
BASE_PACK = "default"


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


def _packs_with_default_last() -> list:
    """Every pack folder, `default` last so that, where two packs hold a file of the same name, the base pack's is the one the view keeps.

    A pack holds only what it uses (T-15.15): `robot` has a `general` schema tree reduced to `next_step` and a catalog of fields without the text flow's, so the view must not take
    those over the full ones of `default`."""
    folders = []
    for pack in sorted(PACKS.iterdir()):
        if pack.is_dir() and not pack.name.startswith(("_", ".")):
            folders.append(pack)
    folders.sort(key=_is_base_pack)
    return folders


def _is_base_pack(pack: pathlib.Path) -> bool:
    return pack.name == BASE_PACK


def _merge_state_fields() -> None:
    """The catalog of the flat view holds the fields of every pack: each pack lists only the ones its steps and profiles declare."""
    merged = {}
    document = {}
    for pack in _packs_with_default_last():
        source = pack / STATE_FIELDS
        if source.is_file():
            document = json.loads(source.read_text(encoding="utf-8"))
            for field_name, entry in document["fields"].items():
                merged.setdefault(field_name, entry)
    document["fields"] = merged
    target = FLAT_RESOURCES / STATE_FIELDS
    text = json.dumps(
        document,
        indent=2,
        ensure_ascii=False,
    )
    target.write_text(
        text + "\n",
        encoding="utf-8",
    )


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
    for pack in _packs_with_default_last():
        for path in sorted(pack.rglob("*")):
            if path.is_file() and path.name != "pack.json" and "__pycache__" not in path.parts:
                target = FLAT_RESOURCES / path.relative_to(pack)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
    _merge_state_fields()
    for path in sorted(GLOBAL_RESOURCES.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            target = FLAT_RESOURCES / path.relative_to(GLOBAL_RESOURCES)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    stamp_file.write_text(stamp, encoding="utf-8")
    return FLAT_RESOURCES


RESOURCES_VIEW = build()
