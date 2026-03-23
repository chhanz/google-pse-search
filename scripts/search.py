#!/usr/bin/env python3
"""
Web search script with Google PSE and Tavily providers.

Usage:
  python search.py "query"
  python search.py "query" --num 10
  python search.py "query" --lang en --gl us
  python search.py "query" --date d7
  python search.py "query" --exact "must include phrase"
  python search.py "query" --exclude "exclude word"
  python search.py "query" --site example.com
  python search.py "query" --start 11
  python search.py "query" --raw
  python search.py "query" --provider tavily

Environment variables required:
  For Google PSE (default):
    GOOGLE_PSE_KEY   API key
    GOOGLE_CX_ID     Programmable Search Engine ID
  For Tavily:
    TAVILY_API_KEY   Tavily API key
"""

import argparse
import json
import os
import sys

try:
    import requests
except ImportError:
    print("Error: 'requests' library is required.")
    print("  pip install requests")
    sys.exit(1)

API_URL = "https://customsearch.googleapis.com/customsearch/v1"

LANG_MAP = {
    "ko": ("lang_ko", "kr"),
    "en": ("lang_en", "us"),
    "ja": ("lang_ja", "jp"),
    "zh": ("lang_zh-CN", "cn"),
}


def get_env():
    api_key = os.environ.get("GOOGLE_PSE_KEY")
    cx_id = os.environ.get("GOOGLE_CX_ID")
    missing = []
    if not api_key:
        missing.append("GOOGLE_PSE_KEY")
    if not cx_id:
        missing.append("GOOGLE_CX_ID")
    if missing:
        print(f"Error: Missing environment variable(s): {', '.join(missing)}")
        print()
        print("Add them to ~/.openclaw/workspace/.env:")
        print("  GOOGLE_PSE_KEY=your_api_key")
        print("  GOOGLE_CX_ID=your_cx_id")
        sys.exit(1)
    return api_key, cx_id


def build_params(args, api_key, cx_id):
    lang_code = args.lang.lower()
    lr, gl_default = LANG_MAP.get(lang_code, (f"lang_{lang_code}", lang_code))
    gl = args.gl if args.gl else gl_default

    params = {
        "key": api_key,
        "cx": cx_id,
        "q": args.query,
        "num": min(max(1, args.num), 10),
        "lr": lr,
        "gl": gl,
        "hl": lang_code,
        "filter": "1",
    }

    if args.start and args.start > 1:
        params["start"] = args.start
    if args.date:
        params["dateRestrict"] = args.date
    if args.exact:
        params["exactTerms"] = args.exact
    if args.exclude:
        params["excludeTerms"] = args.exclude
    if args.site:
        params["siteSearch"] = args.site

    return params


def format_results(data, args):
    items = data.get("items", [])
    search_info = data.get("searchInformation", {})
    total = search_info.get("formattedTotalResults", "?")
    query = data.get("queries", {}).get("request", [{}])[0].get("searchTerms", args.query)

    lang_code = args.lang.lower()
    gl = args.gl if args.gl else LANG_MAP.get(lang_code, ("", lang_code))[1]

    conditions = [f"lang:{lang_code}", f"region:{gl}"]
    if args.date:
        conditions.append(f"date:{args.date}")
    if args.site:
        conditions.append(f"site:{args.site}")

    lines = []
    lines.append(f'## Search Results: "{query}" ({len(items)} results / ~{total} total)')
    lines.append(f'> Filters: {" · ".join(conditions)}')
    lines.append("")

    if not items:
        lines.append("No results found. Try adjusting your query or removing filters.")
        return "\n".join(lines)

    for i, item in enumerate(items, 1):
        title = item.get("title", "(no title)")
        url = item.get("link", "")
        snippet = item.get("snippet", "").replace("\n", " ").strip()
        lines.append(f"### {i}. [{title}]({url})")
        if snippet:
            lines.append(snippet)
        lines.append("")

    next_page = data.get("queries", {}).get("nextPage", [])
    if next_page:
        next_start = next_page[0].get("startIndex", "")
        lines.append("---")
        lines.append(f"Next page: use `--start {next_start}`")

    return "\n".join(lines)


def search(args):
    api_key, cx_id = get_env()
    params = build_params(args, api_key, cx_id)

    try:
        resp = requests.get(API_URL, params=params, timeout=10)
    except requests.exceptions.Timeout:
        print("Error: Request timed out (10s)")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("Error: Network connection failed")
        sys.exit(1)

    if resp.status_code == 400:
        err = resp.json().get("error", {}).get("message", "")
        print(f"Error: Bad request (400): {err}")
        sys.exit(1)
    elif resp.status_code == 403:
        err = resp.json().get("error", {}).get("message", "")
        if "quota" in err.lower() or "limit" in err.lower():
            print("Error: Daily quota exceeded (100 requests/day). Use --provider tavily as fallback.")
        else:
            print(f"Error: Access denied (403). Check your API key or CX ID.")
            print(f"  Details: {err}")
        sys.exit(1)
    elif resp.status_code == 429:
        print("Error: Rate limit exceeded (429). Use --provider tavily as fallback.")
        sys.exit(1)
    elif not resp.ok:
        print(f"Error: API error ({resp.status_code}): {resp.text[:200]}")
        sys.exit(1)

    data = resp.json()

    if args.raw:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_results(data, args))


def get_tavily_env():
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        print("Error: Missing environment variable: TAVILY_API_KEY")
        print()
        print("Add it to ~/.openclaw/workspace/.env:")
        print("  TAVILY_API_KEY=tvly-your_api_key")
        sys.exit(1)
    return api_key


def _map_date_to_time_range(date_str):
    """Map Google PSE dateRestrict values to Tavily time_range values."""
    if not date_str:
        return None
    mapping = {
        "d1": "day",
        "d7": "week",
        "w1": "week",
        "m1": "month",
        "m3": "month",
        "y1": "year",
    }
    return mapping.get(date_str)


def tavily_search(args):
    try:
        from tavily import TavilyClient
    except ImportError:
        print("Error: 'tavily-python' library is required for Tavily provider.")
        print("  pip install tavily-python")
        sys.exit(1)

    api_key = get_tavily_env()
    client = TavilyClient(api_key=api_key)

    # Warn about Google-only flags that have no effect with Tavily
    google_only = []
    if args.gl:
        google_only.append("--gl")
    if args.exact:
        google_only.append("--exact")
    if args.exclude:
        google_only.append("--exclude")
    if args.start > 1:
        google_only.append("--start")
    if args.lang and args.lang != "ko":
        google_only.append("--lang")
    if google_only:
        print(f"Warning: {', '.join(google_only)} ignored by the Tavily provider.")

    kwargs = {
        "query": args.query,
        "max_results": min(max(1, args.num), 10),
        "search_depth": args.depth,
    }

    if args.site:
        kwargs["include_domains"] = [args.site]

    time_range = _map_date_to_time_range(args.date)
    if time_range:
        kwargs["time_range"] = time_range

    try:
        response = client.search(**kwargs)
    except Exception as e:
        print(f"Error: Tavily search failed: {e}")
        sys.exit(1)

    if args.raw:
        print(json.dumps(response, ensure_ascii=False, indent=2))
    else:
        print(format_tavily_results(response, args))


def format_tavily_results(data, args):
    results = data.get("results", [])

    conditions = []
    if args.date:
        conditions.append(f"date:{args.date}")
    if args.site:
        conditions.append(f"site:{args.site}")

    lines = []
    lines.append(f'## Search Results: "{args.query}" ({len(results)} results)')
    if conditions:
        lines.append(f'> Filters: {" · ".join(conditions)}')
    lines.append("")

    if not results:
        lines.append("No results found. Try adjusting your query or removing filters.")
        return "\n".join(lines)

    for i, item in enumerate(results, 1):
        title = item.get("title", "(no title)")
        url = item.get("url", "")
        snippet = item.get("content", "").replace("\n", " ").strip()
        lines.append(f"### {i}. [{title}]({url})")
        if snippet:
            lines.append(snippet)
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Web search (Google PSE or Tavily)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("query", help="Search query")
    parser.add_argument("--provider", choices=["google", "tavily"], default="google",
                        help="Search provider (default: google)")
    parser.add_argument("--num", type=int, default=5, help="Number of results (1-10, default: 5)")
    parser.add_argument("--lang", default="ko", help="Language code (default: ko, e.g. en, ja)")
    parser.add_argument("--gl", default="", help="Region code override (e.g. us, jp)")
    parser.add_argument("--date", default="", help="Date restriction (e.g. d7, m1, y1)")
    parser.add_argument("--exact", default="", help="Phrase that must appear in results")
    parser.add_argument("--exclude", default="", help="Word or phrase to exclude")
    parser.add_argument("--site", default="", help="Restrict search to a specific site")
    parser.add_argument("--start", type=int, default=1, help="Start index for pagination (default: 1)")
    parser.add_argument("--depth", choices=["basic", "advanced"], default="advanced",
                        help="Tavily search depth (default: advanced, costs 2 credits; basic costs 1)")
    parser.add_argument("--raw", action="store_true", help="Print raw JSON response (debug)")

    args = parser.parse_args()

    if args.provider == "tavily":
        tavily_search(args)
    else:
        search(args)


if __name__ == "__main__":
    main()
