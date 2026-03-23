# google-pse-search

An OpenClaw agent skill for web search powered by the Google Programmable Search Engine (PSE) API.

## Overview

- Primary search tool for all web queries (Korean and English)
- Better search quality than DuckDuckGo, especially for Korean content
- Supports date filtering, site-specific search, pagination, and more

## Requirements

Set the following environment variables in `~/.openclaw/workspace/.env`:

**Google PSE (default provider):**
```
GOOGLE_PSE_KEY=your_api_key
GOOGLE_CX_ID=your_cx_id
```

**Tavily (optional alternative provider):**
```
TAVILY_API_KEY=tvly-your_api_key
```

Install dependencies:
```bash
pip install requests          # required for Google PSE
pip install tavily-python     # required for Tavily provider
```

## Usage

See [SKILL.md](SKILL.md) for full usage instructions.
