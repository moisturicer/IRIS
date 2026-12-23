"""Rate configuration through a fresh settings import, independent of local .env."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


RATE_KEYS = (
    "API_THROTTLE_ANON", "API_THROTTLE_USER", "API_THROTTLE_AI_QUERY",
    "API_THROTTLE_LOGIN", "API_THROTTLE_REGISTER", "API_THROTTLE_DATA_EXPORT",
    "API_THROTTLE_AI_RUNTIME_EDGE",
    "API_THROTTLE_ANON_BURST", "API_THROTTLE_USER_BURST", "API_THROTTLE_AI_QUERY_BURST",
    "API_THROTTLE_LOGIN_BURST", "API_THROTTLE_REGISTER_BURST",
    "API_THROTTLE_COMMENT", "API_THROTTLE_COMMENT_BURST",
    "API_THROTTLE_AI_ATTACHMENT", "API_THROTTLE_UNILINK", "API_THROTTLE_UNILINK_DAY",
)
# Soft limits (IR-999): a per-minute burst and a daily backstop per budget.
DEFAULT_RATES = {
    "anon_burst": "180/minute", "anon": "30000/day",
    "user_burst": "180/minute", "user": "75000/day",
    "ai_query_burst": "15/minute", "ai_query": "750/day",
    "ai_overview": "600/hour",
    "auth_login_burst": "120/minute", "auth_login": "3000/day",
    "auth_register_burst": "60/minute", "auth_register": "750/day",
    "personal_data_export": "5/hour", "ai_runtime_edge": "10000/hour",
    "public_comment_burst": "10/minute", "public_comment": "200/day",
    "ai_attachment": "60/hour",
    "unilink_submission": "10/hour", "unilink_submission_day": "30/day",
}


def boot_settings(module="base", **overrides):
    env = {key: value for key, value in os.environ.items() if key not in RATE_KEYS}
    env.update(SECRET_KEY="test-only", DB_NAME="test", DB_USER="test", DB_PASSWORD="test")
    env.update(overrides)
    return subprocess.run(
        [sys.executable, "-c", (
            "import decouple; decouple.config = decouple.Config(decouple.RepositoryEmpty()); "
            f"from config.settings.{module} import REST_FRAMEWORK; import json; "
            "print(json.dumps(REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']))"
        )],
        cwd=Path(__file__).resolve().parents[2], env=env, capture_output=True, text=True,
    )


@pytest.mark.parametrize("debug", ["True", "False"])
@pytest.mark.parametrize("module", ["base", "development"])
def test_unset_rates_keep_existing_defaults_even_in_debug(debug, module):
    result = boot_settings(module, DEBUG=debug)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == DEFAULT_RATES


@pytest.mark.parametrize("key,scope,value", [
    ("API_THROTTLE_ANON", "anon", "10000/day"),
    ("API_THROTTLE_USER", "user", "100000/day"),
    ("API_THROTTLE_AI_QUERY", "ai_query", "6000/hour"),
    ("API_THROTTLE_LOGIN", "auth_login", "9000/hour"),
    ("API_THROTTLE_REGISTER", "auth_register", "900/hour"),
    ("API_THROTTLE_DATA_EXPORT", "personal_data_export", "90/hour"),
    ("API_THROTTLE_AI_RUNTIME_EDGE", "ai_runtime_edge", "20000/hour"),
    ("API_THROTTLE_ANON_BURST", "anon_burst", "900/minute"),
    ("API_THROTTLE_USER_BURST", "user_burst", "900/minute"),
    ("API_THROTTLE_AI_QUERY_BURST", "ai_query_burst", "90/minute"),
    ("API_THROTTLE_LOGIN_BURST", "auth_login_burst", "900/minute"),
    ("API_THROTTLE_REGISTER_BURST", "auth_register_burst", "900/minute"),
    ("API_THROTTLE_COMMENT", "public_comment", "500/day"),
    ("API_THROTTLE_COMMENT_BURST", "public_comment_burst", "30/minute"),
    ("API_THROTTLE_AI_ATTACHMENT", "ai_attachment", "200/hour"),
    ("API_THROTTLE_UNILINK", "unilink_submission", "50/hour"),
    ("API_THROTTLE_UNILINK_DAY", "unilink_submission_day", "90/day"),
])
@pytest.mark.parametrize("module", ["base", "development"])
def test_each_rate_can_be_overridden_independently(key, scope, value, module):
    result = boot_settings(module, **{key: value})
    assert result.returncode == 0, result.stderr
    expected = {**DEFAULT_RATES, scope: value}
    assert json.loads(result.stdout) == expected


@pytest.mark.parametrize("key", RATE_KEYS)
@pytest.mark.parametrize("value", ["", "lots", "-1/day", "0/hour", "1/week", "1/", "1.5/hour"])
def test_malformed_rates_refuse_startup_and_name_the_setting(key, value):
    result = boot_settings(**{key: value})
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    assert f"{key} must be a positive rate" in result.stderr
