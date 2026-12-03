"""
Production's scanner can't outlive clamd again (IR-1363, ADR-074 decisions 7-9).

The image's /init ends in `tail -f /dev/null`, so on its own the container kept
running after clamd died, `restart: unless-stopped` never acted, and every upload
was refused until someone restarted it. `deploy/clamav/watch.sh` runs /init and
ends the container when clamd is gone or silent. These tests fail if the service
stops using it. CI's `malware-scan` job runs the script itself against the real
image and kills clamd.

No database and no Django settings -- it reads files.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PROD = (REPO_ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
E2E = (REPO_ROOT / "docker-compose.e2e.yml").read_text(encoding="utf-8")
WATCH = REPO_ROOT / "deploy" / "clamav" / "watch.sh"


def _clamav():
    return PROD.split("\n  clamav:\n", 1)[1].split("\n\n  ", 1)[0]


def test_the_scanner_starts_through_the_watch_script_under_tini():
    body = _clamav()
    assert re.search(
        r'^    entrypoint: \["/sbin/tini", "--", "/bin/sh", "/iris/watch\.sh"\]$', body, re.MULTILINE
    ), "without watch.sh the container outlives a dead clamd (IR-1363)"
    assert re.search(r"^      - \./deploy/clamav/watch\.sh:/iris/watch\.sh:ro$", body, re.MULTILINE)


def test_the_container_ending_is_what_restarts_it():
    # watch.sh only ends the container; this policy is what starts it again.
    assert re.search(r"^    restart: unless-stopped$", _clamav(), re.MULTILINE)


def test_the_image_gives_up_on_a_socket_within_the_scripts_first_answer_limit():
    assert re.search(r"^      - CLAMD_STARTUP_TIMEOUT=600$", _clamav(), re.MULTILINE)


def test_the_script_keeps_adr_074s_limits():
    text = WATCH.read_text(encoding="utf-8")
    limits = dict(re.findall(r'^([A-Z_]+)="\$\{IRIS_CLAMAV_[A-Z_]+:-(\d+)\}"$', text, re.MULTILINE))
    assert limits == {
        "PING_EVERY": "10",
        "SILENT_LIMIT": "300",  # decision 8: after clamd has answered
        "FIRST_LIMIT": "600",  # decision 8: before its first answer
        "FAIL_PAUSE": "60",  # decision 7: a start that fails
        "FRESHCLAM_REPEAT": "3600",  # decision 9: logged hourly
    }
    # It runs the image's /init rather than starting clamd itself (decision 7).
    assert re.search(r"^/bin/sh /init &$", text, re.MULTILINE)


def test_the_script_is_checked_out_with_lf_line_endings():
    # A CRLF copy fails inside the Linux container (IR-318); .gitattributes pins deploy/**/*.sh.
    assert b"\r\n" not in WATCH.read_bytes()


def test_core_journeys_run_the_same_scanner_as_production():
    # docker-compose.e2e.yml extends the production file; replacing the entrypoint
    # there would test a scanner production doesn't run.
    e2e_clamav = re.search(r"^  clamav:\n((?:    .*\n|\s*\n)*)", E2E, re.MULTILINE)
    assert e2e_clamav is None or "entrypoint" not in e2e_clamav.group(1)
