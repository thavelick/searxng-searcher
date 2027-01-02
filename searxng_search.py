#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["httpx", "beautifulsoup4"]
# ///

import argparse
import json
import os
import sys

import httpx
from bs4 import BeautifulSoup

# Constants
SEARXNG_URL = "https://searxng.tristanhavelick.com"
COOKIE_FILE = "/tmp/searxng_cookies.json"
JINA_READER_BASE_URL = "https://r.jina.ai"

# SearXNG's limiter answers 429 without Accept-Language, and redirects to the
# home page unless the Sec-Fetch headers look like a browser opening a page.
SEARCH_HEADERS = {
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-Dest": "document",
}

# Timeouts and limits
AUTH_TIMEOUT = 30.0
META_EXTRACTION_TIMEOUT = 15.0
FULL_CONTENT_TIMEOUT = 30.0
FULL_CONTENT_MAX_CHARS = 10000

# Result limits - defaults and maximums
DEFAULT_BASIC_RESULTS = 5
DEFAULT_ENHANCED_RESULTS = 1
MAX_BASIC_RESULTS = 10
MAX_ENHANCED_RESULTS = 5

# HTTP status codes
HTTP_REDIRECT = 302
HTTP_OK = 200
HTTP_UNAUTHORIZED = 401
HTTP_FORBIDDEN = 403


def create_parser():
    parser = argparse.ArgumentParser(
        description="Search SearXNG with optional full content and meta extraction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  searxng_search.py "python tutorial"                    # Basic search (5 results)
  searxng_search.py "python tutorial" -n 10              # Basic search (10 results)
  searxng_search.py "python tutorial" -f 2               # Full content + meta for 2 results
  searxng_search.py "python tutorial" -f 1 -n 8          # Full content + meta (1), basic (8)

Example results:

Basic search:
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

With meta info:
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

With full content:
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
        """,
    )
    parser.add_argument("query", help="Search terms")
    parser.add_argument(
        "--full-count",
        "-f",
        type=int,
        metavar="N",
        help=f"Fetch full content AND meta info for N results (max {MAX_ENHANCED_RESULTS}, default {DEFAULT_ENHANCED_RESULTS})",
    )
    parser.add_argument(
        "--results",
        "-n",
        type=int,
        metavar="N",
        help=f"Number of basic results (max {MAX_BASIC_RESULTS}, default {DEFAULT_BASIC_RESULTS})",
    )
    return parser


def authenticate_searxng(client, searxng_url, password):
    """Authenticate with SearXNG"""
    print("Authenticating with SearXNG...", file=sys.stderr)

    response = client.post(
        f"{searxng_url}/login",
        data={"password": password},
        follow_redirects=False,
    )

    if response.status_code != HTTP_REDIRECT:
        print(f"Authentication failed (HTTP {response.status_code})", file=sys.stderr)
        sys.exit(1)


def search_searxng(query, full_count=None, basic_count=None):
    """Search SearXNG and optionally fetch full content/meta"""
    password = os.getenv("SEARXNG_PASSWORD")
    if not password:
        print(
            "Error: SEARXNG_PASSWORD environment variable is required", file=sys.stderr
        )
        sys.exit(1)

    searxng_url = SEARXNG_URL
    cookie_file = COOKIE_FILE

    # Validate and set defaults for counts
    if full_count is not None:
        if full_count > MAX_ENHANCED_RESULTS:
            print(
                f"Warning: Full content limited to {MAX_ENHANCED_RESULTS} results, using {MAX_ENHANCED_RESULTS}",
                file=sys.stderr,
            )
            full_count = MAX_ENHANCED_RESULTS
        elif full_count < 0:
            full_count = 0
    else:
        full_count = 0

    if basic_count is not None:
        if basic_count > MAX_BASIC_RESULTS:
            print(
                f"Warning: Basic results limited to {MAX_BASIC_RESULTS} results, using {MAX_BASIC_RESULTS}",
                file=sys.stderr,
            )
            basic_count = MAX_BASIC_RESULTS
        elif basic_count < 1:
            basic_count = 1
    else:
        basic_count = DEFAULT_BASIC_RESULTS

    # Determine total results needed
    result_limit = max(basic_count, full_count)

    # Load existing cookies if available
    cookies = httpx.Cookies()
    if os.path.exists(cookie_file):
        try:
            with open(cookie_file) as f:
                cookie_data = json.load(f)
                for name, value in cookie_data.items():
                    cookies.set(name, value)
        except (json.JSONDecodeError, OSError):
            # If cookie file is corrupted, continue without cookies
            pass

    with httpx.Client(
        timeout=AUTH_TIMEOUT, cookies=cookies, headers=SEARCH_HEADERS
    ) as client:
        # Try search first
        search_url = f"{searxng_url}/search"
        params = {"q": f"!startpage {query}", "format": "json"}

        response = client.get(search_url, params=params)

        # If auth failed, authenticate and retry
        if response.status_code in [HTTP_REDIRECT, HTTP_UNAUTHORIZED, HTTP_FORBIDDEN]:
            authenticate_searxng(client, searxng_url, password)
            response = client.get(search_url, params=params)

            if response.status_code != HTTP_OK:
                print(
                    f"Search failed after authentication (HTTP {response.status_code})",
                    file=sys.stderr,
                )
                sys.exit(1)

        if response.status_code != HTTP_OK:
            print(f"Search failed (HTTP {response.status_code})", file=sys.stderr)
            sys.exit(1)

        # Save cookies for future use
        try:
            cookie_data = dict(client.cookies)
            with open(cookie_file, "w") as f:
                json.dump(cookie_data, f)
        except OSError:
            # If we can't save cookies, continue anyway
            pass

        data = response.json()
        results = data.get("results", [])[:result_limit]

        # Process results
        processed_results = []
        for i, result in enumerate(results):
            processed_result = {
                "search_results_title": result.get("title", ""),
                "url": result.get("url", ""),
                "search_snippet": result.get("content", ""),
            }

            # Add full content AND meta info if within full_count
            if i < full_count:
                # Get meta info
                page_title, meta_desc = extract_meta_info(result.get("url", ""))
                processed_result["page_title"] = page_title
                processed_result["meta_description"] = meta_desc

                # Get full content
                full_content_text = fetch_full_content(result.get("url", ""))
                processed_result["full_content"] = full_content_text

            processed_results.append(processed_result)

        return {"query": query, "results": processed_results}


def extract_meta_info(url):
    """Extract meta description and title from a webpage"""
    if not url:
        return "", ""

    try:
        print(f"Extracting meta info from: {url}", file=sys.stderr)
        with httpx.Client(timeout=META_EXTRACTION_TIMEOUT) as client:
            response = client.get(url, follow_redirects=True)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Extract title
            title_tag = soup.find("title")
            page_title = title_tag.get_text().strip() if title_tag else ""

            # Extract meta description
            meta_desc_tag = soup.find("meta", attrs={"name": "description"})
            if not meta_desc_tag:
                meta_desc_tag = soup.find("meta", attrs={"property": "og:description"})

            meta_description = (
                meta_desc_tag.get("content", "").strip() if meta_desc_tag else ""
            )

            return page_title, meta_description

    except (httpx.HTTPError, httpx.TimeoutException, httpx.RequestError) as e:
        print(f"Failed to extract meta info from {url}: {e}", file=sys.stderr)
        return "", ""


def fetch_full_content(url):
    """Fetch full content using r.jina.ai"""
    if not url:
        return ""

    try:
        print(f"Fetching full content for: {url}", file=sys.stderr)
        with httpx.Client(timeout=FULL_CONTENT_TIMEOUT) as client:
            response = client.get(f"{JINA_READER_BASE_URL}/{url}")
            response.raise_for_status()

            # Limit response size to avoid huge outputs
            content = response.text[:FULL_CONTENT_MAX_CHARS]
            return content

    except (httpx.HTTPError, httpx.TimeoutException, httpx.RequestError) as e:
        print(f"Failed to fetch full content from {url}: {e}", file=sys.stderr)
        return ""


def main():
    parser = create_parser()
    args = parser.parse_args()

    try:
        result = search_searxng(args.query, args.full_count, args.results)
        print(json.dumps(result, indent=2))
    except KeyboardInterrupt:
        sys.exit(1)


if __name__ == "__main__":
    main()
