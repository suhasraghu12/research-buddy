from unittest.mock import MagicMock, patch

import pytest
import requests

from tools import save_notes, search_arxiv, search_wikipedia

FAKE_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/1234.5678</id>
    <published>2026-01-01T00:00:00Z</published>
    <title>Test
      Paper</title>
    <summary>An abstract.</summary>
  </entry>
</feed>"""
EMPTY_FEED = b'<feed xmlns="http://www.w3.org/2005/Atom"></feed>'


def fake_get(content):
    return patch("requests.get", return_value=MagicMock(content=content))


def test_search_arxiv_parses_feed():
    with fake_get(FAKE_FEED):
        out = search_arxiv(query="test", max_results=1)
    assert "### Test Paper" in out
    assert "2026-01-01" in out
    assert "http://arxiv.org/abs/1234.5678" in out


def test_search_arxiv_requires_every_word():
    with fake_get(FAKE_FEED) as get:
        search_arxiv(query='"multi-agent" AND (planning)')
    params = get.call_args.kwargs["params"]
    assert params["search_query"] == "all:multi-agent AND all:planning"
    assert params["sortBy"] == "relevance"


def test_search_arxiv_newest_first():
    with fake_get(FAKE_FEED) as get:
        search_arxiv(query="rag", newest_first=True)
    assert get.call_args.kwargs["params"]["sortBy"] == "submittedDate"


@pytest.mark.parametrize("asked, sent", [(0, 1), (5, 5), (99, 10)])
def test_search_arxiv_clamps_max_results(asked, sent):
    with fake_get(FAKE_FEED) as get:
        search_arxiv(query="rag", max_results=asked)
    assert get.call_args.kwargs["params"]["max_results"] == sent


def test_search_arxiv_no_results():
    with fake_get(EMPTY_FEED):
        assert "No papers found" in search_arxiv(query="rag")


def test_search_arxiv_blank_query_skips_request():
    with fake_get(FAKE_FEED) as get:
        assert "no searchable words" in search_arxiv(query=" !? ")
    get.assert_not_called()


def test_search_arxiv_network_error():
    with patch("requests.get", side_effect=requests.ConnectionError("offline")):
        assert "arXiv search failed" in search_arxiv(query="rag")


def test_search_arxiv_bad_xml():
    with fake_get(b"<html>oops"):
        assert "arXiv search failed" in search_arxiv(query="rag")


@pytest.mark.parametrize("tool", [search_arxiv, search_wikipedia, save_notes])
def test_tools_can_be_exported_to_hub(tool):
    assert tool.to_dict()["name"] == tool.name


def test_save_notes_writes_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    msg = save_notes(title="Agentic RAG!", content="hello")
    assert (tmp_path / "notes" / "agentic-rag.md").read_text(encoding="utf-8").endswith("hello\n")
    assert msg == "Saved notes to notes/agentic-rag.md"


def test_save_notes_stays_in_notes_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    save_notes(title="../../evil", content="x")
    assert [p.name for p in (tmp_path / "notes").iterdir()] == ["evil.md"]
    assert [p.name for p in tmp_path.iterdir()] == ["notes"]


def test_search_wikipedia_orders_and_links():
    pages = {"1": {"index": 2, "title": "B"}, "2": {"index": 1, "title": "A (x y)", "extract": "Intro."}}
    with patch("requests.get", return_value=MagicMock(json=lambda: {"query": {"pages": pages}})):
        out = search_wikipedia(query="a")
    assert out.index("### A (x y)") < out.index("### B")
    assert "https://en.wikipedia.org/wiki/A_%28x_y%29" in out


def test_search_wikipedia_no_results():
    with patch("requests.get", return_value=MagicMock(json=lambda: {"batchcomplete": ""})):
        assert "No articles found" in search_wikipedia(query="zzz")


def test_search_wikipedia_network_error():
    with patch("requests.get", side_effect=requests.Timeout("slow")):
        assert "Wikipedia search failed" in search_wikipedia(query="a")
