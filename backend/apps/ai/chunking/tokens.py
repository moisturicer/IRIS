"""Token counting with the ``voyage-context-4`` tokenizer (IR-287).

The vocabulary (Qwen2 BPE) is vendored, not downloaded: a byte-for-byte copy
of the model repository's ``tokenizer.json``, pinned by
:data:`TOKENIZER_SHA256` and a test, so replacing it is a visible act rather
than a silent re-chunking of the corpus. It is read from disk once per
process, never over a network.
"""

from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from tokenizers import Tokenizer

TOKENIZER_PATH = Path(__file__).parent / "tokenizer" / "voyage-context-4.json"

#: HuggingFace ``voyageai/voyage-context-4`` at revision
#: ``8ca946072a18e398cd61f2ad0243b56d0350b1db``.
TOKENIZER_SHA256 = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"

TOKENIZER_ID = "voyage-context-4"


@lru_cache(maxsize=1)
def get_tokenizer() -> "Tokenizer":
    """The tokenizer, loaded once per process and lazily: it is a 7 MB load."""
    from tokenizers import Tokenizer

    return Tokenizer.from_file(str(TOKENIZER_PATH))


@lru_cache(maxsize=2048)
def count_tokens(text: str) -> int:
    """Count ``text`` in tokens, without special tokens.

    The cache is keyed on text alone; tests that vary the counter replace this
    function, not the vocabulary under it.
    """
    if not text.strip():
        return 0
    return len(get_tokenizer().encode(text, add_special_tokens=False).ids)


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """``text`` cut to at most ``max_tokens`` tokens, as a literal prefix.

    Cut by character offsets: decoding the first n ids could split a multi-byte
    character. Not cached, so long answers are not held in memory.
    """
    if max_tokens <= 0:
        return ""
    encoding = get_tokenizer().encode(text, add_special_tokens=False)
    if len(encoding.ids) <= max_tokens:
        return text
    return text[: encoding.offsets[max_tokens - 1][1]]
