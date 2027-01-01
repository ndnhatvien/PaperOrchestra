#!/usr/bin/env python3
"""
arxiv_search.py — Free, keyless arXiv search client for Phase 1 candidate discovery.

arXiv is the premier open-access repository for preprints in Wireless Communications
(cs.IT, math.IT, eess.SP), Computer Systems & Hardware (cs.AR, cs.NI), and Machine Learning.
This script uses arXiv's official public API (https://export.arxiv.org/api/query)
using Python standard library only (no external dependencies, no API key needed).

Usage:
    python arxiv_search.py --query "Reconfigurable Intelligent Surfaces 6G beamforming"
    python arxiv_search.py --query "near threshold systolic array" --num-results 10
    python arxiv_search.py --query "massive MIMO" --category "eess.SP" --discovered-for "related_work[1]"
    python arxiv_search.py --query "..." --raw

Output format:
    List of candidates compatible with literature-review-agent:
    [
        {
            "title": "...",
            "snippet": "...",
            "source_url": "http://arxiv.org/abs/...",
            "authors": ["Author 1", "Author 2"],
            "year": 2024,
            "arxiv_id": "2401.12345",
            "discovered_for": ["..."]
        }
    ]
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ARXIV_API_URL = "https://export.arxiv.org/api/query"
DEFAULT_NUM = 10
MAX_NUM = 50
SNIPPET_CAP = 1500
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def build_arxiv_url(query: str, num_results: int = 10, category: str | None = None) -> str:
    clean_q = re.sub(r"[^\w\s\-\+]", " ", query).strip()
    words = clean_q.split()
    query_parts = [f"all:{w}" for w in words if w]
    search_expr = "+AND+".join(urllib.parse.quote(part, safe=":-") for part in query_parts)
    if not search_expr:
        raise ValueError("query cannot be empty")

    if category:
        if not re.fullmatch(r"[A-Za-z0-9.-]+", category):
            raise ValueError("invalid category")
        search_expr = f"cat:{category}+AND+({search_expr})"

    params = {
        "search_query": search_expr,
        "start": 0,
        "max_results": min(max(1, num_results), MAX_NUM),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    # Note: search_query must preserve literal +AND+ without quote_plus converting it to %2B
    encoded_params = urllib.parse.urlencode({k: v for k, v in params.items() if k != "search_query"})
    return f"{ARXIV_API_URL}?search_query={search_expr}&{encoded_params}"


def parse_arxiv_response(xml_data: str, discovered_for: list[str] | None = None) -> list[dict]:
    """Parse arXiv Atom XML response into standard candidate format."""
    candidates = []
    disc_for = list(discovered_for or [])
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError:
        return candidates

    for entry in root.findall("atom:entry", ATOM_NS):
        title_el = entry.find("atom:title", ATOM_NS)
        if title_el is None or not title_el.text:
            continue
        title = " ".join(title_el.text.strip().split())

        # URL and arXiv ID
        id_el = entry.find("atom:id", ATOM_NS)
        source_url = id_el.text.strip() if id_el is not None and id_el.text else ""
        arxiv_id_m = re.search(r"abs/([0-9]+\.[0-9]+)(?:v[0-9]+)?", source_url)
        arxiv_id = arxiv_id_m.group(1) if arxiv_id_m else ""

        # Summary / abstract
        summary_el = entry.find("atom:summary", ATOM_NS)
        snippet = " ".join(summary_el.text.strip().split()) if summary_el is not None and summary_el.text else ""
        if len(snippet) > SNIPPET_CAP:
            snippet = snippet[:SNIPPET_CAP] + "..."

        # Authors
        authors = []
        for author in entry.findall("atom:author", ATOM_NS):
            name_el = author.find("atom:name", ATOM_NS)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        # Year
        pub_el = entry.find("atom:published", ATOM_NS)
        year = None
        if pub_el is not None and pub_el.text:
            year_m = re.match(r"^(\d{4})", pub_el.text.strip())
            if year_m:
                year = int(year_m.group(1))

        candidates.append({
            "title": title,
            "snippet": snippet,
            "source_url": source_url,
            "authors": authors,
            "year": year,
            "arxiv_id": arxiv_id,
            "discovered_for": disc_for,
        })

    return candidates


def search_arxiv(query: str, num_results: int = 10, category: str | None = None,
                 discovered_for: list[str] | None = None) -> list[dict]:
    url = build_arxiv_url(query, num_results, category)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PaperOrchestra-arXiv-Client/1.0 (academic research)"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                xml_text = resp.read().decode("utf-8", errors="replace")
                ET.fromstring(xml_text)
                return parse_arxiv_response(xml_text, discovered_for)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"arXiv HTTP {exc.code}") from exc
            retry = exc.headers.get("Retry-After", "")
            time.sleep(min(10, max(1, int(retry))) if retry.isdigit() else 2 ** (attempt+1))
        except urllib.error.URLError as exc:
            if attempt == 2:
                raise RuntimeError("arXiv transport failed") from exc
            time.sleep(2 ** (attempt+1))
    raise RuntimeError("arXiv retry limit exceeded")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--query", required=True, help="Search terms")
    parser.add_argument("--num-results", type=int, default=DEFAULT_NUM, help="Number of results (1-50)")
    parser.add_argument("--category", help="Optional category filter (e.g., eess.SP, cs.IT, cs.AR)")
    parser.add_argument("--discovered-for", action="append", default=[], help="Tracking tag for which section requested this")
    parser.add_argument("--raw", action="store_true", help="Print formatted JSON to stdout")
    args = parser.parse_args()

    try:
        results = search_arxiv(args.query, args.num_results, args.category, args.discovered_for)
    except (RuntimeError, ValueError, ET.ParseError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not results:
        print(f"WARN: No results returned from arXiv for query: {args.query}", file=sys.stderr)
        print("[]")
        return 0

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
