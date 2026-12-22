"""ADR-079 §13: evaluation libraries install only from requirements/evaluation.txt (IR-1427)."""

import re
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[4]
REQUIREMENTS = BACKEND / "requirements"
EVALUATION_ONLY = ("ragas", "ranx")


def _names(path: Path) -> set[str]:
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            names.add(re.split(r"[\s<>=!~\[;]", line, maxsplit=1)[0].lower())
    return names


@pytest.mark.parametrize("name", EVALUATION_ONLY)
def test_each_evaluation_library_is_pinned_in_the_evaluation_requirements(name):
    text = (REQUIREMENTS / "evaluation.txt").read_text(encoding="utf-8")
    assert re.search(rf"^{name}==\d+\.\d+\.\d+\s*$", text, re.M)


def test_no_other_requirements_file_names_an_evaluation_library():
    for path in REQUIREMENTS.glob("*.txt"):
        if path.name != "evaluation.txt":
            assert not _names(path) & set(EVALUATION_ONLY), path.name


def test_the_backend_image_does_not_install_the_evaluation_requirements():
    assert "evaluation.txt" not in (BACKEND / "Dockerfile").read_text(encoding="utf-8")
