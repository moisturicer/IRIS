"""One way to reach a model, `llm_for(task)`, and it stays that way (IR-388): no
caller may bring back the untasked `llm()` accessor.
"""

from __future__ import annotations

import pytest

from apps.ai.composition import CompositionRoot

pytestmark = pytest.mark.django_required


def test_the_untasked_accessor_is_gone():
    assert not hasattr(CompositionRoot, "llm"), (
        "CompositionRoot.llm() came back. Every caller reaches a model "
        "through llm_for(task) -- a bare accessor is the untasked path "
        "IR-388 removed, and the one every earlier Inference-task ticket "
        "left in place only so callers could migrate off it gradually."
    )
