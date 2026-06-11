from __future__ import annotations
import json
import re


def detect_content_type(content: str) -> str:
    stripped = content.strip()

    if stripped.startswith(("{", "[")):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, (list, dict)):
                return "json"
        except (json.JSONDecodeError, ValueError):
            pass

    CODE_PATTERNS = [
        r"^(import |from \w+ import )",
        r"^(def |async def |class )",
        r"^(function |const |let |var |export )",
        r"^(fn |pub fn |impl |struct |enum |trait )",
        r"^(public |private |protected |static )\w",
        r"^@\w+",
    ]
    lines = stripped.split("\n")[:20]
    code_score = sum(
        1 for line in lines if any(re.match(p, line.strip()) for p in CODE_PATTERNS)
    )
    if code_score >= 2:
        return "code"

    LOG_PATTERNS = [
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}",
        r"\[\d{2}/\w+/\d{4}",
        r"\b(ERROR|WARN|INFO|DEBUG|FATAL)\b",
        r"^\d{10,13}\s",
    ]
    log_score = sum(
        1 for line in lines[:10] if any(re.search(p, line) for p in LOG_PATTERNS)
    )
    if log_score >= 2:
        return "logs"

    return "text"
