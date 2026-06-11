from __future__ import annotations
import json

from mcp_compressor.detector import detect_content_type


def test_json_array():
    content = json.dumps([{"id": i, "name": f"item{i}"} for i in range(5)])
    assert detect_content_type(content) == "json"


def test_json_object():
    content = json.dumps({"key": "value", "nested": {"a": 1}})
    assert detect_content_type(content) == "json"


def test_python_code():
    content = "import os\nimport sys\n\ndef foo():\n    pass\n\nclass Bar:\n    pass"
    assert detect_content_type(content) == "code"


def test_logs():
    lines = [
        "2024-01-01T10:00:00 INFO Starting",
        "2024-01-01T10:00:01 ERROR Connection refused",
        "2024-01-01T10:00:02 WARN Retrying",
    ]
    assert detect_content_type("\n".join(lines)) == "logs"


def test_plain_text():
    content = "Hello world\nThis is some text\nNothing special here"
    assert detect_content_type(content) == "text"
