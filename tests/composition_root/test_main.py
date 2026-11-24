"""`composition_root.main`: the module path, HTTP_ADDR and AI_AGENT_RELOAD stay (Dockerfile, k8s), and importing it works with the real files and no keys."""
import os
import subprocess
import sys

from tests.application.engine.assembly.helpers import ROOT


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


def test_importing_main_in_a_fresh_process_builds_the_app_with_no_keys_and_leaves_the_working_directory(tmp_path):
    wheel = str(next(iter(sorted((ROOT / "vendor").glob("shared_logging-*.whl")))))          # -I ignores PYTHONPATH: the paths go in the code
    code = ("import os, sys; sys.path.insert(0, %r); sys.path.append(%r); before = os.getcwd(); import composition_root.main as m; "
            "assert type(m.app).__name__ == 'FastAPI' and os.getcwd() == before; print('built')" % (
                str(ROOT),
                wheel,
            ))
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
    out = subprocess.run(
        [sys.executable, "-I", "-c", code],
        cwd=str(tmp_path),
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert out.returncode == 0 and "built" in out.stdout, out.stderr[-2000:]
