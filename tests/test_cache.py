from __future__ import annotations

from mcp_compressor.cache import cleanup, retrieve, store


def test_store_and_retrieve():
    content = "hello world unique content abc123"
    rid = store(content)
    assert len(rid) == 12
    assert retrieve(rid) == content


def test_retrieve_missing_returns_none():
    assert retrieve("doesnotexist") is None


def test_store_unique_ids():
    rid1 = store("content one")
    rid2 = store("content two")
    assert rid1 != rid2


def test_cleanup_returns_int():
    assert isinstance(cleanup(), int)
