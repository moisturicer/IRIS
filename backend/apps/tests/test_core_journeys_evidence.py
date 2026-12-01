"""
A core-journeys run whose stack never starts still keeps its evidence (IR-1362).

The step used to write into a folder only Playwright creates, and hid the
failure. Its script is run here against a stub `docker`.

No database and no Django settings -- it reads files.
"""

import os
import re
import subprocess
import textwrap
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = (REPO_ROOT / ".github" / "workflows" / "core-journeys.yml").read_text(encoding="utf-8")
EVIDENCE = ["clamav-memory.txt", "containers.txt", "kernel-oom.txt", "stack.log"]

posix_only = pytest.mark.skipif(os.name != "posix", reason="the step is a bash script on a Linux runner")


def _step(name):
    body = WORKFLOW.split(f"      - name: {name}\n", 1)[1]
    return re.split(r"^      - |^  \S", body, maxsplit=1, flags=re.MULTILINE)[0]


def _script(name):
    return textwrap.dedent(_step(name).split("        run: |\n", 1)[1])


def _run(cwd, docker):
    stubs = cwd / "stubs"
    stubs.mkdir()
    for name, body in {"docker": docker, "sudo": "echo boot ok", "free": "echo mem"}.items():
        stub = stubs / name
        stub.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
        stub.chmod(0o755)
    env = dict(os.environ, PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}")
    # GitHub runs a step's script with `bash -e`.
    return subprocess.run(
        ["bash", "-e", "-c", _script("Save the stack's evidence")],
        cwd=cwd, env=env, capture_output=True, text=True, timeout=60,
    )


@posix_only
def test_the_evidence_is_saved_when_playwright_never_made_the_folder(tmp_path):
    (tmp_path / "e2e").mkdir()
    result = _run(tmp_path, "echo stub-output")
    out = tmp_path / "e2e" / "test-results"
    assert result.returncode == 0, result.stderr
    assert "::warning" not in result.stdout
    assert sorted(p.name for p in out.iterdir()) == EVIDENCE
    assert all(p.read_text(encoding="utf-8").strip() for p in out.iterdir())


@posix_only
def test_a_file_that_cannot_be_saved_warns_and_does_not_replace_the_first_failure(tmp_path):
    (tmp_path / "e2e").mkdir()
    result = _run(tmp_path, "echo no daemon >&2; exit 1")
    assert result.returncode == 0
    for name in ["stack.log", "containers.txt", "clamav-memory.txt"]:
        assert re.search(rf"^::warning .*{re.escape(name)}", result.stdout, re.MULTILINE), result.stdout
    assert "kernel-oom.txt" not in result.stdout


@posix_only
def test_a_folder_that_cannot_be_made_warns(tmp_path):
    (tmp_path / "e2e").mkdir()
    (tmp_path / "e2e" / "test-results").write_text("in the way", encoding="utf-8")
    result = _run(tmp_path, "echo stub-output")
    assert result.returncode == 0
    for name in ["could not be created", *EVIDENCE]:
        assert re.search(rf"^::warning .*{re.escape(name)}", result.stdout, re.MULTILINE), result.stdout


def test_the_public_artifact_never_holds_the_runs_secrets():
    script = _script("Save the stack's evidence")
    inspects = re.findall(r"docker (?:image )?inspect(?! --format '\{\{)", script)
    assert inspects == [], "read named fields only: whole inspect output holds the environment"
    fields = re.findall(r"\{\{(?:range |if )?(\.[\w.]+)", script)
    assert set(fields) <= {
        ".Name", ".State.Status", ".State.Health", ".State.Health.Status", ".State.Health.Log",
        ".State.OOMKilled", ".State.ExitCode", ".State.StartedAt", ".State.FinishedAt",
        ".RestartCount", ".Config.Image", ".Image", ".RepoDigests", ".Start", ".ExitCode", ".Output", ".",
    }, set(fields)
    assert not re.search(r"\bconfig\b(?!=)", script)
    # The env file is read by Compose and never copied or printed.
    assert re.findall(r"\S+ e2e/\.env\.e2e", script) == ["--env-file e2e/.env.e2e"]


def test_the_evidence_step_runs_after_a_failure_and_before_the_upload():
    assert "if: ${{ !cancelled() }}" in _step("Save the stack's evidence")
    names = re.findall(r"^      - name: (.+)$", WORKFLOW, re.MULTILINE)
    order = [names.index(n) for n in ("Save the stack's evidence", "Upload the evidence", "Summarise the run")]
    assert order == sorted(order)


@pytest.mark.parametrize("step, missing", [
    ("Summarise the run", "No evidence artifact was saved"),
    ("Open or update the failure issue", "No artifact was saved"),
])
def test_an_artifact_is_named_only_if_one_was_uploaded(step, missing):
    body = _step(step)
    assert re.search(
        r'if \[ -n "\$ARTIFACT_ID" \]; then\n.*core-journeys-\$SHA.*\n +else\n.*' + missing, body
    )
    assert "ARTIFACT_ID: ${{" in body
