"""Shared admission for paid provider attempts (ADR-041).

Every physical attempt (each retry and fallback model too) reserves its worst-case
cost in Postgres before sending, against shared campaign, per-run and concurrency
limits.

Import submodules by name, never re-export here: the chat adapter imports `scope`,
and `errors` imports the adapter.
"""
