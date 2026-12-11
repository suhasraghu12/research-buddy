# Part 1: PRD — ResearchBuddy

## 1. Overview

| | |
|---|---|
| **Product** | ResearchBuddy, an AI research assistant agent |
| **Owner** | You |
| **Stack** | Python 3.10+, smolagents, Hugging Face Inference Providers, Gradio, Hugging Face Spaces |
| **Status** | Draft v1 |
| **Timeline** | 2 weeks |

ResearchBuddy is an agent that takes a research question, searches arXiv and the web, reads the results, and writes a short summary with links. It can also save the summary as a markdown notes file.

## 2. Problem

Students and developers who want to learn a new AI topic, like "agentic RAG", spend hours searching arXiv, skimming abstracts and collecting links. They need a fast first-pass overview with sources.

## 3. Goals and non-goals

**Goals**
- G1: Answer a research question with a summary that cites at least 3 real papers or links.
- G2: Show the agent's reasoning steps, so the user can see which tools it called.
- G3: Run free on Hugging Face Inference Providers (no OpenAI key needed).
- G4: Be deployed publicly on a Hugging Face Space.
- G5 (learning goal): Understand the smolagents agent loop well enough to contribute.

**Non-goals (v1)**
- Downloading or reading full PDFs
- User accounts or saved history
- Fine-tuning any model

## 4. Target users

- **Primary:** Students learning AI/ML who want quick topic overviews
- **Secondary:** Developers keeping up with new papers

## 5. User stories

| ID | As a… | I want to… | So that… |
|---|---|---|---|
| US1 | student | ask "What is agentic RAG?" | I get a short overview with sources |
| US2 | student | see recent papers on a topic | I know what's new |
| US3 | user | see which tools the agent used | I can trust and check the answer |
| US4 | user | save the answer as a notes file | I can study it later |
| US5 | visitor | try it in my browser | I don't need to install anything |

## 6. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | `search_arxiv` tool: search arXiv by keyword and return title, date, link and abstract | Must |
| FR2 | Web search tool, using smolagents' built-in `WebSearchTool` | Must |
| FR3 | `save_notes` tool: write the final summary to a `.md` file | Should |
| FR4 | `CodeAgent` that combines the tools and runs at most 8 steps | Must |
| FR5 | Gradio chat UI that shows the agent's steps | Must |
| FR6 | Command-line mode (`python agent.py "question"`) | Should |
| FR7 | arXiv tool published on the Hugging Face Hub so others can reuse it | Could |

## 7. Non-functional requirements

- **Latency:** a typical answer in under 60 seconds
- **Cost:** stays within the free Inference Providers tier for light use
- **Security:** the HF token is never committed. It lives in `.env` locally and in Space secrets when deployed.
- **Code quality:** formatted with `ruff`, with unit tests for each tool
- **Reliability:** tools handle network errors and empty results without crashing

## 8. Architecture

```
User ──► Gradio UI (app.py) ──► CodeAgent (agent.py)
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
              search_arxiv    WebSearchTool    save_notes
              (arXiv API)     (DuckDuckGo)     (local .md)
                                   │
                                   ▼
                     LLM via InferenceClientModel
                  (Hugging Face Inference Providers)
```

How the agent loop works: the LLM writes Python code that calls tools → smolagents runs it → the result goes back to the LLM → repeat until it calls `final_answer()`.

## 9. Milestones

| Milestone | Days | Deliverable |
|---|---|---|
| M1: Setup | 1 | GitHub repo, virtual env, HF token working |
| M2: Hello agent | 2 | Agent answers a question using the built-in web search |
| M3: Custom tools | 3–5 | `search_arxiv` and `save_notes`, with tests |
| M4: UI | 6–7 | Gradio app runs locally |
| M5: Deploy | 8 | Live on a Hugging Face Space |
| M6: Share | 9–10 | arXiv tool on the Hub, README with demo GIF |
| M7: Contribute | 11–14 | First issue opened or assigned on smolagents |

## 10. Success metrics

- 5 different test questions answered with at least 3 valid links each
- All tests pass and `ruff` is clean
- Space is live and shareable
- At least one well-written issue opened on smolagents, based on something you hit while building

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Free-tier rate limits | Cap `max_steps`, use a smaller model, cache results while testing |
| Model invents (hallucinates) papers | Prompt it to cite only links returned by tools, and check outputs by hand |
| arXiv API slow or down | Timeout plus a clear error message, with web search as a fallback |
| Token leaked to GitHub | `.env` in `.gitignore` from the very first commit |

---

