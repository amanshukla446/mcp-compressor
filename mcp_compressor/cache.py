from __future__ import annotations
import hashlib
import pathlib
import time
from typing import Optional

CACHE_DIR = pathlib.Path.home() / ".mcp-compressor" / "cache"
TTL_HOURS = 24
MAX_CACHE_MB = 500


def _ensure() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def store(content: str) -> str:
    _ensure()
    digest = hashlib.sha256(content.encode()).hexdigest()[:12]
    (CACHE_DIR / f"{digest}.txt").write_text(content, encoding="utf-8")
    return digest


def retrieve(retrieval_id: str) -> Optional[str]:
    cache_root = CACHE_DIR.resolve()
    path = (CACHE_DIR / f"{retrieval_id}.txt").resolve()
    if not str(path).startswith(str(cache_root)):
        return None
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def cleanup() -> int:
    if not CACHE_DIR.exists():
        return 0
    cutoff = time.time() - TTL_HOURS * 3600
    removed = 0
    for f in CACHE_DIR.glob("*.txt"):
        if f.stat().st_mtime < cutoff:
            f.unlink()
            removed += 1
    return removed


def evict_if_needed() -> None:
    if not CACHE_DIR.exists():
        return
    files = sorted(CACHE_DIR.glob("*.txt"), key=lambda f: f.stat().st_mtime)
    total = sum(f.stat().st_size for f in files)
    limit = MAX_CACHE_MB * 1024 * 1024
    for f in files:
        if total <= limit:
            break
        total -= f.stat().st_size
        f.unlink()
