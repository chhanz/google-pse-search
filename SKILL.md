---
name: google-pse-search
description: >
  Web search skill powered by Google PSE (Programmable Search Engine) API or Tavily.
  Primary search tool for all web queries — Korean and English alike.
  Better search quality than DuckDuckGo, especially for Korean content.
  Triggers: "search for", "find", "look up", news/current events, recent info,
  date-filtered searches, site-specific searches, any general web search request.
  Requires environment variables: GOOGLE_PSE_KEY + GOOGLE_CX_ID (Google) or TAVILY_API_KEY (Tavily).
  Use --provider tavily when TAVILY_API_KEY is set, or as fallback on Google quota exceeded.
---

# Google PSE Search

## Search Tool Priority

```
1st: google-pse-search (--provider google)  ← default for all web searches
1st: google-pse-search (--provider tavily)  ← alternative when TAVILY_API_KEY is set
2nd: web_fetch          ← when URL is known (official docs, specific pages)
3rd: duckduckgo-search  ← last-resort fallback
```

## Basic Usage

```bash
# Skill directory
SKILL_DIR=~/.openclaw/workspace/skills/google-pse-search

# Default search (Korean, kr region)
python $SKILL_DIR/scripts/search.py "query"

# English search
python $SKILL_DIR/scripts/search.py "search query" --lang en

# Recent results (last 7 days)
python $SKILL_DIR/scripts/search.py "query" --date d7

# More results (up to 10)
python $SKILL_DIR/scripts/search.py "query" --num 10

# Site-specific search
python $SKILL_DIR/scripts/search.py "query" --site example.com

# Exact phrase / exclude terms
python $SKILL_DIR/scripts/search.py "query" --exact "must include" --exclude "exclude this"

# Pagination (page 2)
python $SKILL_DIR/scripts/search.py "query" --start 11

# Tavily provider
python $SKILL_DIR/scripts/search.py "query" --provider tavily
python $SKILL_DIR/scripts/search.py "query" --provider tavily --num 10
python $SKILL_DIR/scripts/search.py "query" --provider tavily --site example.com
python $SKILL_DIR/scripts/search.py "query" --provider tavily --date d7
python $SKILL_DIR/scripts/search.py "query" --provider tavily --depth basic
```

## Options

| Option | Default | Description |
|--------|---------|-------------|
| `--provider` | google | Search provider (`google` or `tavily`) |
| `--num N` | 5 | Number of results (1–10) |
| `--lang LANG` | ko | Language code (ko/en/ja/zh) |
| `--gl GL` | auto by lang | Region code override (Google only) |
| `--date DATE` | — | Date restriction (d7/m1/y1 etc.) |
| `--exact PHRASE` | — | Phrase that must appear in results (Google only) |
| `--exclude TERM` | — | Term to exclude from results (Google only) |
| `--site SITE` | — | Restrict to a specific site |
| `--depth` | advanced | Tavily search depth: `basic` (1 credit) or `advanced` (2 credits) |
| `--start N` | 1 | Start index for pagination (Google only) |
| `--raw` | — | Print raw JSON (debug) |

## Error Handling

| Error | Cause | Action |
|-------|-------|--------|
| Missing env vars | .env not configured | Set GOOGLE_PSE_KEY + GOOGLE_CX_ID or TAVILY_API_KEY |
| HTTP 403/429 | Google quota exceeded | Use `--provider tavily` as fallback |
| HTTP 400 | Invalid parameters | Check option values |
| 0 results | Query or filter issue | Adjust query or remove filters |

## API Reference

→ See `references/api-params.md` for full parameter list, date restriction formats, and language codes.
