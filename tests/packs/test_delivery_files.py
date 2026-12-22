"""T-15.11 (ADR-025): the delivery files agree with each other and with the decisions: the pack lines of `requirements.txt` hold the name of a token and never a value, the build reads the
tokens from a BuildKit secret and from nowhere else, the workflows collect them by prefix, and `AI_AGENT_PACKS_DIR` is in every place a setting must be. The files are only read; `docker
build` is not run."""
import re

from tests.support.assembly import ROOT


def _text(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def _pack_lines():
    lines = []
    for line in _text("requirements.txt").splitlines():
        if re.match(
            r"^[A-Za-z0-9_.-]+\s*@\s*git\+",
            line.strip(),
        ):
            lines.append(line.strip())
    return lines


def test_a_pack_line_of_requirements_names_its_token_variable_and_never_holds_a_token():
    for line in _pack_lines():
        address = line.split("@ git+", 1)[1]
        user = re.match(r"https?://([^/@]*)@", address)
        assert user is None or re.fullmatch(
            r"\$\{PACK_TOKEN_[A-Z0-9_]+\}",
            user.group(1),
        ), line
        assert re.search(r"@v\d+\.\d+\.\d+$", address), line
        assert "default" not in line.split("@")[0], line


def test_the_documented_example_lines_hold_the_name_of_a_variable_only():
    documented = [line for line in _text("requirements.txt").splitlines() if "git+https://" in line and line.startswith("#")]
    assert documented
    for line in documented:
        for user in re.findall(r"https://([^/@\s]+)@", line):
            assert user.startswith("${PACK_TOKEN_") and user.endswith("}"), line


def test_the_dockerfile_reads_the_tokens_from_a_build_secret_and_keeps_them_out_of_arg_and_env():
    dockerfile = _text("Dockerfile")
    assert "--mount=type=secret,id=pack_tokens" in dockerfile and "/run/secrets/pack_tokens" in dockerfile
    for line in dockerfile.splitlines():
        stripped = line.strip()
        if stripped.startswith(("ARG", "ENV")) or stripped.endswith("\\"):
            assert "TOKEN" not in stripped.upper() or stripped.startswith("#") or "pack_tokens" in stripped or "mount" in stripped
    assert "COPY packs ./packs" in dockerfile


def test_the_build_workflow_collects_every_pack_token_by_prefix_and_passes_them_as_a_secret_file():
    build = _text(".github/workflows/~step-4-build.yml")
    assert 'startswith("PACK_TOKEN_")' in build and "secret-files:" in build and "pack_tokens=" in build
    assert "rm -f" in build and "pack_tokens.env" in build
    assert "build-args" in build and "TOKEN" not in build.split("build-args")[1].split("Delete the pack tokens file")[0]
    test = _text(".github/workflows/~step-3-test.yml")
    assert 'startswith("PACK_TOKEN_")' in test and "GITHUB_ENV" in test and test.index("Export the pack tokens") < test.index("Install Dependencies")


def test_the_deploy_never_passes_a_pack_token_to_the_cluster():
    deploy = _text(".github/workflows/~step-6-deploy.yml")
    assert "PACK_TOKEN" not in deploy


def test_the_packs_folder_setting_is_in_every_place_a_setting_must_be():
    for relative in (
        ".env.example",
        ".env.github",
        "docs/configuration/environment-variables.md",
    ):
        assert "AI_AGENT_PACKS_DIR" in _text(relative), relative
    deploy = _text(".github/workflows/~step-6-deploy.yml")
    assert "AI_AGENT_PACKS_DIR: ${{ vars.AI_AGENT_PACKS_DIR }}" in deploy
    assert "AI_AGENT_WATCH_CONFIG AI_AGENT_PACKS_DIR" in deploy
    env_github = _text(".env.github")
    assert "PACK_TOKEN_" in env_github and re.search(
        r"^PACK_TOKEN_[A-Z]+=\S",
        env_github,
        re.MULTILINE,
    ) is None


def test_no_file_of_the_project_holds_the_value_of_a_pack_token():
    token_shape = re.compile(r"(ghp_|github_pat_)[A-Za-z0-9_]{20,}")
    for relative in (
        "requirements.txt",
        "Dockerfile",
        ".env.example",
        ".env.github",
        ".github/workflows/~step-3-test.yml",
        ".github/workflows/~step-4-build.yml",
        "docs/deployment/deployment.md",
        "docs/security/security.md",
    ):
        assert token_shape.search(_text(relative)) is None, relative
