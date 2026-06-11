from __future__ import annotations
import json
import re
from typing import Tuple


def compress(content: str, content_type: str) -> Tuple[str, dict]:
    handlers = {
        "json": compress_json,
        "logs": compress_logs,
        "code": compress_code,
        "text": compress_text,
    }
    return handlers.get(content_type, compress_text)(content)


def compress_json(content: str) -> Tuple[str, dict]:
    try:
        data = json.loads(content)
    except (json.JSONDecodeError, ValueError):
        return compress_text(content)

    if isinstance(data, list):
        original_len = len(data)
        if original_len > 20:
            data = data[:10] + [{"_omitted": original_len - 15}] + data[-5:]
        compressed = [_compress_obj(item) if isinstance(item, dict) else item for item in data]
        result = json.dumps(compressed, separators=(",", ":"))
    elif isinstance(data, dict):
        result = json.dumps(_compress_obj(data), separators=(",", ":"))
    else:
        result = json.dumps(data, separators=(",", ":"))

    return result, {"type": "json"}


def _compress_obj(obj: dict) -> dict:
    out = {}
    for k, v in obj.items():
        if isinstance(v, str) and len(v) > 100:
            out[k] = v[:80] + "…"
        elif isinstance(v, list) and len(v) > 10:
            out[k] = v[:5] + [f"…+{len(v) - 5}"]
        elif isinstance(v, dict):
            out[k] = _compress_obj(v)
        else:
            out[k] = v
    return out


def compress_logs(content: str) -> Tuple[str, dict]:
    lines = content.split("\n")

    IMPORTANT = re.compile(
        r"(ERROR|WARN|WARNING|FATAL|CRITICAL|EXCEPTION|TRACEBACK"
        r"|failed|failure|at line|File \"|line \d+)",
        re.IGNORECASE,
    )

    keep: set[int] = set()
    for i in range(min(3, len(lines))):
        keep.add(i)
    for i in range(max(0, len(lines) - 3), len(lines)):
        keep.add(i)

    for i, line in enumerate(lines):
        if IMPORTANT.search(line):
            keep.update([max(0, i - 1), i, min(len(lines) - 1, i + 1)])

    # Deduplicate exact-duplicate lines only — normalized dedup drops real context
    seen_exact: set[str] = set()
    deduped: set[int] = set()
    for i in sorted(keep):
        key = lines[i].strip()
        if key not in seen_exact:
            deduped.add(i)
            seen_exact.add(key)

    result_lines = []
    prev = -1
    for i in sorted(deduped):
        if prev >= 0 and i > prev + 1:
            result_lines.append(f"... {i - prev - 1} lines omitted ...")
        result_lines.append(lines[i])
        prev = i

    return "\n".join(result_lines), {"type": "logs", "lines_omitted": len(lines) - len(deduped)}


def compress_code(content: str) -> Tuple[str, dict]:
    lines = content.split("\n")
    result: list[str] = []
    i = 0
    lines_omitted = 0
    in_body = False
    body_marker_written = False

    SIG = re.compile(
        r"^(import |from \w|def |async def |class |function |const |let |var |"
        r"export |fn |pub fn |impl |struct |enum |trait |type |@\w|#)"
    )

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        indent = len(line) - len(line.lstrip()) if stripped else 0

        if not stripped:
            result.append(line)
            i += 1
            in_body = False
            body_marker_written = False
            continue

        if indent == 0 and SIG.match(stripped):
            in_body = False
            body_marker_written = False
            result.append(line)
            i += 1
            # Keep first body line (docstring / first statement)
            if i < len(lines) and lines[i].strip():
                next_indent = len(lines[i]) - len(lines[i].lstrip())
                if next_indent > 0:
                    result.append(lines[i])
                    i += 1
                    in_body = True
            continue

        if in_body and indent > 0:
            if not body_marker_written:
                prefix = "  " * (indent // 4)
                result.append(f"{prefix}# ... body omitted")
                body_marker_written = True
            lines_omitted += 1
            i += 1
            continue

        in_body = False
        body_marker_written = False
        result.append(line)
        i += 1

    return "\n".join(result), {"type": "code", "lines_omitted": lines_omitted}


def compress_text(content: str) -> Tuple[str, dict]:
    lines = content.split("\n")

    # Collapse excessive blank lines
    deduped: list[str] = []
    blanks = 0
    for line in lines:
        if not line.strip():
            blanks += 1
            if blanks <= 1:
                deduped.append(line)
        else:
            blanks = 0
            deduped.append(line)

    # Remove exact duplicate lines
    seen: set[str] = set()
    unique: list[str] = []
    for line in deduped:
        key = line.strip()
        if not key or key not in seen:
            unique.append(line)
            if key:
                seen.add(key)

    omitted = 0
    if len(unique) > 100:
        omitted = len(unique) - 55
        unique = unique[:40] + [f"... {omitted} lines omitted ..."] + unique[-15:]

    return "\n".join(unique), {"type": "text", "lines_omitted": omitted}
