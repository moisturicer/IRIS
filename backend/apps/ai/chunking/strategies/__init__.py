"""Chunking strategies. Importing this package registers the production one."""

from . import structural  # noqa: F401  (import registers the strategy)

__all__ = ["structural"]
