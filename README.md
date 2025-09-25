# SearXNG Searcher

A Python script for searching SearXNG with optional full content and meta extraction.

## Features

- **Authentication handling** with cookie persistence
- **Basic search results** with configurable limits
- **Full content extraction** via Jina Reader API
- **Meta information extraction** (page title, meta description)
- **Configurable result limits** for both basic and enhanced results

## Authentication

This script is designed to work with SearXNG instances protected by [just-auth](https://github.com/thavelick/just-auth), a simple password-based authentication system. The script handles authentication automatically and persists cookies for subsequent requests.

## Requirements

- Python 3.7+
- `httpx` library
- `beautifulsoup4` library
- `SEARXNG_PASSWORD` environment variable set

The script uses inline script dependencies (PEP 723) and is designed to work with `uv run`.

## Usage

```bash
# Basic search (5 results by default)
searxng_search.py "python tutorial"

# Basic search with custom result count
searxng_search.py "python tutorial" -n 10

# Enhanced search with full content and meta extraction
searxng_search.py "python tutorial" -f 2

# Mixed: full content for 1 result, basic for 8 results
searxng_search.py "python tutorial" -f 1 -n 8
```

## Environment Variables

- `SEARXNG_PASSWORD` - Password for your SearXNG instance (required)

## Output Formats

### Basic Search
```json
{
  "query": "search terms",
  "results": [
    {
      "search_results_title": "Page Title",
      "url": "https://example.com",
      "search_snippet": "Search engine snippet..."
    }
  ]
}
```

### With Meta Information
```json
{
  "query": "search terms",
  "results": [
    {
      "search_results_title": "Page Title",
      "url": "https://example.com",
      "search_snippet": "Search engine snippet...",
      "page_title": "Actual Page Title from HTML",
      "meta_description": "Meta description from page"
    }
  ]
}
```

### With Full Content
```json
{
  "query": "search terms",
  "results": [
    {
      "search_results_title": "Page Title",
      "url": "https://example.com",
      "search_snippet": "Search engine snippet...",
      "full_content": "Complete markdown content..."
    }
  ]
}
```

## Development

### Makefile Commands

- `make lint` - Run ruff linter with automatic fixes
- `make format` - Format code with ruff
- `make help` - Show available commands

### Configuration

The script includes several configurable constants at the top of the file:

- `SEARXNG_URL` - Your SearXNG instance URL
- `DEFAULT_BASIC_RESULTS` / `MAX_BASIC_RESULTS` - Result limits
- `DEFAULT_ENHANCED_RESULTS` / `MAX_ENHANCED_RESULTS` - Enhanced result limits
- Various timeout settings

## License

MIT License - see [LICENSE](LICENSE) file for details.