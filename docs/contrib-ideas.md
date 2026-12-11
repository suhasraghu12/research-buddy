# smolagents contribution ideas

Problems hit while building ResearchBuddy (smolagents 1.26.0, Python 3.12, Windows 10).
Before reporting one, check for an existing issue and try the latest release.

## 1. WebSearchTool reports a bot challenge as "No results found"

- **Hit when:** running a web search for "agentic RAG" with the default DuckDuckGo engine.
- **Seen:** `Exception: No results found! Try a less restrictive/shorter query.`
- **Cause:** DuckDuckGo answered HTTP 202 with a CAPTCHA page. `raise_for_status()` accepts 202 and the parser finds no links.
- **Why it matters:** the agent is told to reword its query, so it spends its steps on retries that can't work.
- **Read first:** closed issues [#1501](https://github.com/huggingface/smolagents/issues/1501) and [#1386](https://github.com/huggingface/smolagents/issues/1386) look related; check how they were resolved.
- **Possible fix:** detect the challenge page and raise an error saying the search was blocked.

```python
from smolagents import WebSearchTool

WebSearchTool()("agentic RAG")
```

## 2. GradioUI.launch() defaults to share=True

- **Hit when:** writing `app.py`. `GradioUI(agent).launch()` opens a public link to an agent that runs code locally.
- **Likely not worth pursuing:** [PR #2270](https://github.com/huggingface/smolagents/pull/2270) proposed `share=False` and was closed. Read why first.

## 3. WebSearchTool(engine="bing") returns junk results

- **Hit when:** searching "agentic RAG artificial intelligence" while working around idea 1.
- **Seen:** results about Scratch, Pinterest and dictionary entries, so the agent used up its steps. The first try looked fine.
- **Cause:** not confirmed; probably Bing's response to automated requests.

## 4. The default InferenceClientModel model is not available

- **Hit when:** running `InferenceClientModel()` with a new Hugging Face account.
- **Seen:** `Qwen/Qwen3-Next-80B-A3B-Thinking is not supported by any provider you have enabled.`
- **Check first:** whether this depends on account settings, and whether a newer release changes the default.
