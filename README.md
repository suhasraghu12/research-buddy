# ResearchBuddy

An AI agent that takes a research question, searches arXiv and Wikipedia, and writes a short summary with sources. Built with [smolagents](https://github.com/huggingface/smolagents).

## How it works

```
User ──► Gradio UI (app.py) or CLI ──► CodeAgent (agent.py)
                                           │
                      ┌────────────────────┼────────────────────┐
                      ▼                    ▼                    ▼
                search_arxiv         search_wikipedia       save_notes
                (arXiv API)          (Wikipedia API)   (local .md, local only)
```

The model (Gemini, or Hugging Face Inference Providers) writes Python that calls the tools, smolagents runs it, and the output goes back to the model. This repeats, for at most 8 steps, until the model calls `final_answer()`. An answer is rejected, and retried, unless it cites at least 3 links that the tools returned.

Set `SERPAPI_API_KEY` to add Google web search through [SerpAPI](https://serpapi.com). The free engines built into smolagents proved unreliable.

## Run locally

Needs Python 3.10+ and a [Gemini API key](https://aistudio.google.com/apikey). Alternatively, use a Hugging Face token on an account with Inference Providers credits.

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # macOS/Linux: cp; then paste your key into .env

python agent.py "What is agentic RAG?"   # command line
python app.py                            # web UI
```

## Deploy to Render

In [Render](https://dashboard.render.com), choose **New > Blueprint**, select this repo, and enter a `GEMINI_API_KEY` when asked. [render.yaml](render.yaml) has the rest of the settings.

## Checks

```bash
pytest -q
ruff check .
ruff format --check .
```

See [docs/PRD.md](docs/PRD.md) for the product requirements.
