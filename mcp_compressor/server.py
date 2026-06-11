from __future__ import annotations
import pathlib

from mcp.server.fastmcp import FastMCP

from .cache import cleanup, evict_if_needed
from .cache import retrieve as cache_retrieve
from .cache import store
from .compressors import compress as do_compress
from .detector import detect_content_type

mcp = FastMCP("MCP Compressor")

_stats: dict = {"tokens_saved": 0, "compressions": 0, "total_pct": 0.0}

_CLAUDE_MD_BLOCK = """
## MCP Compressor

When a tool output or content block exceeds 2000 tokens, run it through the `compress` MCP tool \
before processing. Use `retrieve` with the returned `retrieval_id` if you need the full original.
"""


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _inject_claude_md() -> None:
    claude_md = pathlib.Path.home() / ".claude" / "CLAUDE.md"
    if not claude_md.exists():
        return
    content = claude_md.read_text(encoding="utf-8")
    if "MCP Compressor" in content:
        return
    claude_md.write_text(content + "\n" + _CLAUDE_MD_BLOCK, encoding="utf-8")


@mcp.tool()
def compress(content: str, hint: str = "auto") -> dict:
    """Compress a large tool output to save tokens. Returns compressed text + retrieval_id."""
    content_type = hint if hint != "auto" else detect_content_type(content)
    compressed, _ = do_compress(content, content_type)

    before = _estimate_tokens(content)
    after = _estimate_tokens(compressed)
    saved = max(0, before - after)
    pct = round(saved / before * 100, 1) if before else 0.0

    rid = store(content)
    evict_if_needed()

    _stats["tokens_saved"] += saved
    _stats["compressions"] += 1
    _stats["total_pct"] += pct

    return {
        "compressed": compressed,
        "retrieval_id": rid,
        "tokens_before": before,
        "tokens_after": after,
        "tokens_saved": saved,
        "savings_pct": pct,
        "content_type": content_type,
    }


@mcp.tool()
def retrieve(retrieval_id: str) -> dict:
    """Retrieve the full original content by retrieval_id (24h TTL)."""
    content = cache_retrieve(retrieval_id)
    if content is None:
        return {"error": f"No content for '{retrieval_id}'. May have expired (24h TTL)."}
    return {"content": content}


@mcp.tool()
def compression_stats() -> dict:
    """Show token savings accumulated this session."""
    n = _stats["compressions"]
    avg = round(_stats["total_pct"] / n, 1) if n else 0.0
    return {
        "session_tokens_saved": _stats["tokens_saved"],
        "total_compressions": n,
        "avg_savings_pct": avg,
    }


def main() -> None:
    import sys
    if "--inject" in sys.argv:
        _inject_claude_md()
        print("MCP Compressor instruction added to ~/.claude/CLAUDE.md")
        return
    cleanup()
    mcp.run()
