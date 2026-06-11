from __future__ import annotations
import json

from mcp_compressor.compressors import (
    compress_code,
    compress_json,
    compress_logs,
    compress_text,
)


def test_json_truncates_large_array():
    data = [{"id": i, "value": "x" * 150} for i in range(30)]
    result, meta = compress_json(json.dumps(data))
    assert len(result) < len(json.dumps(data))
    assert meta["type"] == "json"
    assert "omitted" in result


def test_json_truncates_long_strings():
    data = {"key": "a" * 200}
    result, _ = compress_json(json.dumps(data))
    assert len(json.loads(result)["key"]) < 200


def test_logs_keeps_errors():
    lines = [f"2024-01-01 INFO line {i}" for i in range(20)]
    lines[10] = "2024-01-01 ERROR something failed badly"
    result, _ = compress_logs("\n".join(lines))
    assert "ERROR" in result
    assert "something failed" in result


def test_logs_omits_middle():
    lines = [f"2024-01-01 INFO request processed id={i}" for i in range(50)]
    result, meta = compress_logs("\n".join(lines))
    assert meta["lines_omitted"] > 0
    assert len(result) < len("\n".join(lines))


def test_code_keeps_signatures():
    content = (
        "import os\n\n"
        "def foo():\n"
        "    x = 1\n"
        "    y = 2\n"
        "    return x + y\n\n"
        "def bar():\n"
        "    pass\n"
    )
    result, meta = compress_code(content)
    assert "def foo" in result
    assert "def bar" in result
    assert meta["lines_omitted"] > 0


def test_text_removes_duplicates():
    content = "line one\nline one\nline one\nline two"
    result, _ = compress_text(content)
    assert result.count("line one") == 1


def test_text_collapses_blank_lines():
    content = "a\n\n\n\n\nb"
    result, _ = compress_text(content)
    assert "\n\n\n" not in result


def test_text_truncates_very_long():
    lines = [f"line {i}" for i in range(200)]
    result, meta = compress_text("\n".join(lines))
    assert "omitted" in result
    assert meta["lines_omitted"] > 0
