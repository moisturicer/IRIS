"""ADR-079 §13: evaluation libraries install only from requirements/evaluation.txt (IR-1427)."""

import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[4]
REQUIREMENTS = BACKEND / "requirements"
EVALUATION_ONLY = ("ragas",)


def _names(path: Path) -> set[str]:
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            names.add(re.split(r"[\s<>=!~\[;]", line, maxsplit=1)[0].lower())
    return names


def test_ragas_is_pinned_in_the_evaluation_requirements():
    text = (REQUIREMENTS / "evaluation.txt").read_text(encoding="utf-8")
    assert re.search(r"^ragas==\d+\.\d+\.\d+\s*$", text, re.M)


def test_no_other_requirements_file_names_an_evaluation_library():
    for path in REQUIREMENTS.glob("*.txt"):
        if path.name != "evaluation.txt":
            assert not _names(path) & set(EVALUATION_ONLY), path.name


def test_no_image_installs_the_evaluation_requirements():
    for image in ("ai", "backend", "frontend"):
        dockerfile = BACKEND.parent / image / "Dockerfile"
        assert "evaluation.txt" not in dockerfile.read_text(encoding="utf-8"), dockerfile
