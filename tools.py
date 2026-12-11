from smolagents import tool

# Imports live inside each function so the tools are self-contained, as the Hub requires.


@tool
def search_arxiv(query: str, max_results: int = 5, newest_first: bool = False) -> str:
    """Searches arXiv for research papers that contain every word of the query.

    Args:
        query: Two to four keywords, for example "agentic RAG".
        max_results: Number of papers to return, between 1 and 10.
        newest_first: True to sort by submission date, False to sort by relevance.
    """
    import re
    import xml.etree.ElementTree as ET

    import requests

    # arXiv reads a space as OR, so "all:agentic RAG" matches almost everything. Join words with AND.
    words = [w for w in re.findall(r"\w+(?:-\w+)*", query) if w.upper() not in {"AND", "OR", "NOT", "ANDNOT"}]
    if not words:
        return "The query has no searchable words. Try again with two to four keywords."

    atom = "{http://www.w3.org/2005/Atom}"
    try:
        resp = requests.get(
            "https://export.arxiv.org/api/query",
            params={
                "search_query": " AND ".join(f"all:{w}" for w in words),
                "start": 0,
                "max_results": max(1, min(int(max_results), 10)),
                "sortBy": "submittedDate" if newest_first else "relevance",
                "sortOrder": "descending",
            },
            timeout=20,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
    except (requests.RequestException, ET.ParseError) as e:
        return f"arXiv search failed: {e}. Try search_wikipedia instead."

    papers = []
    for entry in root.findall(f"{atom}entry"):
        title = " ".join(entry.findtext(f"{atom}title", "").split())
        abstract = " ".join(entry.findtext(f"{atom}summary", "").split())[:500]
        link = entry.findtext(f"{atom}id", "")
        published = entry.findtext(f"{atom}published", "")[:10]
        papers.append(f"### {title}\n- Published: {published}\n- Link: {link}\n- Abstract: {abstract}")
    return "\n\n".join(papers) if papers else "No papers found. Try fewer or broader keywords."


@tool
def search_wikipedia(query: str, max_results: int = 3) -> str:
    """Searches Wikipedia for background and definitions.

    Args:
        query: One to four keywords, for example "retrieval-augmented generation".
        max_results: Number of articles to return, between 1 and 5.
    """
    from urllib.parse import quote

    import requests

    try:
        resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": max(1, min(int(max_results), 5)),
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exlimit": "max",
            },
            headers={"User-Agent": "ResearchBuddy/1.0"},
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as e:
        return f"Wikipedia search failed: {e}. Try search_arxiv instead."

    if "error" in data:
        return f"Wikipedia search failed: {data['error'].get('info')}. Try search_arxiv instead."
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"])
    articles = []
    for page in pages:
        # quote() escapes parentheses, which would break markdown links.
        link = "https://en.wikipedia.org/wiki/" + quote(page["title"].replace(" ", "_"))
        articles.append(f"### {page['title']}\n- Link: {link}\n- Summary: {page.get('extract', '')[:800]}")
    return "\n\n".join(articles) if articles else "No articles found. Try fewer or broader keywords."


@tool
def save_notes(title: str, content: str) -> str:
    """Saves research notes to a markdown file in the notes/ folder, replacing notes with the same title.

    Args:
        title: Short title for the notes, used as the file name.
        content: The markdown text to save.
    """
    import re
    from pathlib import Path

    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", title).strip("-").lower()[:80] or "notes"
    path = Path("notes") / f"{safe}.md"
    try:
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")
    except OSError as e:
        return f"Could not save notes: {e}"
    return f"Saved notes to {path.as_posix()}"
