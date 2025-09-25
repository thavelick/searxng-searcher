# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a single-file Python script (`searxng_search.py`) for searching SearXNG instances with optional full content and meta extraction. The script is designed as a standalone executable that uses inline script dependencies (PEP 723) and is executed via `uv run`.

## Dependencies and Execution

The script uses PEP 723 inline script dependencies in the shebang:
```python
#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["httpx", "beautifulsoup4"]
# ///
```

Run the script directly: `./searxng_search.py "query"` or `python searxng_search.py "query"`

## Environment Setup

- `SEARXNG_PASSWORD` environment variable is required for authentication
- Script is symlinked from `~/.local/bin/searxng_search.py` to this repository version

## Architecture

The script has four main functional areas:

1. **Authentication flow**: Handles just-auth password authentication with SearXNG, persists cookies in `/tmp/searxng_cookies.json`
2. **Search execution**: Queries SearXNG with `!startpage` prefix, handles auth failures with automatic re-authentication
3. **Content enhancement**: Optional meta extraction (via direct HTTP + BeautifulSoup) and full content extraction (via Jina Reader API at `https://r.jina.ai`)
4. **Result processing**: Transforms SearXNG results into structured JSON with configurable limits for basic vs enhanced results

## Configuration Constants

Key configurable constants at the top of the file:
- `SEARXNG_URL`: Points to the target SearXNG instance
- Result limits: `DEFAULT_BASIC_RESULTS`, `MAX_BASIC_RESULTS`, `DEFAULT_ENHANCED_RESULTS`, `MAX_ENHANCED_RESULTS`
- Timeout settings for different operations
- `JINA_READER_BASE_URL` for full content extraction

## Development Commands

Use the provided Makefile for development tasks:
- `make lint` - Run ruff linter with automatic fixes
- `make format` - Format code with ruff
- `make help` - Show available commands

## Integration with just-auth

The script is specifically designed to work with SearXNG instances protected by the just-auth authentication system. It handles the password-based auth flow and cookie persistence automatically.