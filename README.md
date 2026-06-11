# mcp-compressor

MCP server that compresses large tool outputs before Claude processes them — reducing token usage by 40–95% depending on content type.

## Install

```bash
pip install mcp-compressor
```

## Setup (Claude Code)

**1. Add to `~/.claude/claude_desktop_config.json`:**

```json
{
  "mcpServers": {
    "compressor": {
      "command": "mcp-compressor"
    }
  }
}
```

**2. Inject the usage instruction into your CLAUDE.md (one-time):**

```bash
mcp-compressor --inject
```

This adds a single instruction to `~/.claude/CLAUDE.md` telling Claude to use the `compress` tool on large outputs.

## Tools

| Tool | What it does |
|---|---|
| `compress(content, hint?)` | Compresses content, returns compressed text + `retrieval_id` + savings stats |
| `retrieve(retrieval_id)` | Returns the full original content (24h TTL) |
| `compression_stats()` | Shows token savings for the current session |

## Compression by content type

| Type | Auto-detected when | Savings |
|---|---|---|
| JSON | Valid JSON array or object | 70–90% |
| Logs | Timestamped lines with INFO/ERROR/WARN | 80–95% |
| Code | Has `def`/`class`/`import`/`function` | 40–70% |
| Text | Fallback | 30–50% |

Pass `hint="json"` (or `"logs"`, `"code"`, `"text"`) to skip auto-detection.

## Cache

Originals are stored in `~/.mcp-compressor/cache/` with a 24-hour TTL and a 500MB cap (oldest-first eviction).
