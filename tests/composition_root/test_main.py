"""`composition_root.main`: the module path, HTTP_ADDR and AI_AGENT_RELOAD stay (Dockerfile, k8s), and importing it works with the real files and placeholder keys (the packs need `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` and `DYNAMICS_MCP_URL`, so an empty one stops it)."""
import os
import subprocess
import sys

from tests.support.assembly import ROOT


def test_the_entry_point_is_the_module_path_the_dockerfile_and_k8s_use():
    dockerfile_path = os.path.join(ROOT, "Dockerfile")
    docker = ""
    if os.path.exists(dockerfile_path):
        docker = open(
            dockerfile_path,
            encoding="utf-8",
        ).read()
    if docker:
        assert "composition_root" in docker
    source = open(
        os.path.join(ROOT, "composition_root", "main.py"),
        encoding="utf-8",
    ).read()
    assert "composition_root.main:app" in source and "HTTP_ADDR" in source and "AI_AGENT_RELOAD" in source and "os.chdir" not in source


# The packs need these variables (`requires_env` of their `pack.json`, T-15.4): placeholders are enough to build the app, nothing is called.
VARIABLES_THE_PACKS_NEED = (
    "GOOGLE_API_KEY",
    "ANTHROPIC_API_KEY",
    "DYNAMICS_MCP_URL",
)


def _environment_without_keys(values_of_the_packs_variables):
    """The environment of this process with no real key, no Ollama, no Langfuse, and the variables the packs need set to `values_of_the_packs_variables`.

    A variable already set in the environment wins over `.env` (`ProjectPaths`), so the result does not depend on the `.env` of the machine that runs the test."""
    removed_names = (
        "OLLAMA_URL",
        "DYNAMICS_MCP_URL",
        "LANGFUSE_PUBLIC_KEY",
    )
    environment = {}
    for variable_name, variable_value in os.environ.items():
        if variable_name.endswith("_API_KEY"):
            continue
        if variable_name in removed_names:
            continue
        environment[variable_name] = variable_value
    for variable_name in VARIABLES_THE_PACKS_NEED:
        environment[variable_name] = values_of_the_packs_variables
    return environment


def _import_main_in_a_fresh_process(tmp_path, environment):
    wheel = str(next(iter(sorted((ROOT / "vendor").glob("shared_logging-*.whl")))))          # -I ignores PYTHONPATH: the paths go in the code
    code = ("import os, sys; sys.path.insert(0, %r); sys.path.append(%r); before = os.getcwd(); import composition_root.main as m; "
            "assert type(m.app).__name__ == 'FastAPI' and os.getcwd() == before; print('built')" % (
                str(ROOT),
                wheel,
            ))
    return subprocess.run(
        [sys.executable, "-I", "-c", code],
        cwd=str(tmp_path),
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_importing_main_in_a_fresh_process_builds_the_app_with_placeholder_keys_and_leaves_the_working_directory(tmp_path):
    out = _import_main_in_a_fresh_process(
        tmp_path,
        _environment_without_keys("placeholder"),
    )
    assert out.returncode == 0 and "built" in out.stdout, out.stderr[-2000:]


def test_importing_main_in_a_fresh_process_stops_when_a_variable_a_pack_needs_is_empty(tmp_path):
    out = _import_main_in_a_fresh_process(
        tmp_path,
        _environment_without_keys(""),
    )
    assert out.returncode != 0 and "built" not in out.stdout
    for variable_name in VARIABLES_THE_PACKS_NEED:
        assert variable_name in out.stderr, out.stderr[-2000:]
