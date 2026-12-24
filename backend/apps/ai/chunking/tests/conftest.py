import pytest

from apps.ai.chunking.tokens import get_tokenizer
# Registers the evaluation baseline so the contract suites still run it (IR-1054).
import apps.ai.evaluation.fixed_window  # noqa: F401,E402


@pytest.fixture(scope="session", autouse=True)
def _loaded_tokenizer():
    # The first load (~250 ms) would otherwise trip Hypothesis's 200 ms deadline.
    get_tokenizer()
