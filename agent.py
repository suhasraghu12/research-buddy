import os
import re
import sys

from dotenv import load_dotenv
from smolagents import AgentError, CodeAgent, GoogleSearchTool, InferenceClientModel, OpenAIModel

from tools import save_notes, search_arxiv, search_wikipedia

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-flash-lite-latest"
HF_MODEL = "Qwen/Qwen4-35B-A3B"
DEFAULT_QUESTION = "What is agentic RAG?"

INSTRUCTIONS = """You are ResearchBuddy, a research assistant.
- If the message is only a greeting or thanks, reply in one sentence with final_answer, without searching.
- Otherwise, in your first step, call every search tool you have.
- Set newest_first=True only if the user asks for recent or latest work. Otherwise leave it out.
- If the results are off-topic, retry with fewer or different keywords. After 5 steps, answer with what you have.
- Print tool results and read them before you write the answer.
- Answer with a short markdown summary, then a "Sources" list of at least 3 links.
- Only cite links returned by your tools. Never invent papers or links.
- Call save_notes only if the user asks to save the answer."""


class SafeGoogleSearch(GoogleSearchTool):
    """Google search that reports failures as text.

    Raising would abort the agent's code and lose its other searches, and could log the API key, which is in the URL.
    """

    def forward(self, query: str, filter_year: int | None = None) -> str:
        try:
            return super().forward(query, filter_year)
        except Exception as e:
            return f"Web search failed or found nothing ({type(e).__name__}). Use the other search tools."


class ResearchAgent(CodeAgent):
    def provide_final_answer(self, task):
        """Warns the user when the agent runs out of steps, because smolagents then skips final_answer_checks."""
        message = super().provide_final_answer(task)
        message.content = f"**Warning: I ran out of steps, so this answer is unchecked.**\n\n{message.content}"
        return message


def find_links(text):
    return {link.rstrip(".,;:") for link in re.findall(r"https?://[^\s<>()\[\]\"'`*|]+", text)}


def check_sources(answer, memory, agent=None):
    """Rejects an answer with under 3 links, or with a link no tool returned. The agent sees the error and retries."""
    cited = find_links(str(answer))
    seen = find_links(" ".join(getattr(step, "observations", None) or "" for step in memory.steps))
    if not seen and not cited and len(str(answer)) < 300:
        return True  # a short reply to a greeting
    if invented := cited - seen:
        raise ValueError(f"These links did not come from your tools, remove them: {', '.join(sorted(invented))}")
    if len(cited) < 3:
        raise ValueError(f"The answer cites {len(cited)} links. Cite at least 3 full URLs that your tools printed.")
    return True


def build_model():
    """Uses Gemini if GEMINI_API_KEY is set, otherwise Hugging Face Inference Providers (which needs credits)."""
    load_dotenv()
    model_id = os.getenv("MODEL_ID")
    if key := os.getenv("GEMINI_API_KEY"):
        return OpenAIModel(model_id=model_id or GEMINI_MODEL, api_base=GEMINI_URL, api_key=key)
    if token := os.getenv("HF_TOKEN"):
        return InferenceClientModel(model_id=model_id or HF_MODEL, token=token)
    raise RuntimeError("No API key found. Copy .env.example to .env and add GEMINI_API_KEY or HF_TOKEN.")


def build_agent(model=None, allow_save=True):
    model = model or build_model()

    # smolagents' free web search engines block scripts or return junk, so web search needs a SerpAPI key.
    tools = [search_arxiv, search_wikipedia]
    if os.getenv("SERPAPI_API_KEY"):
        tools.append(SafeGoogleSearch(provider="serpapi"))
    instructions = INSTRUCTIONS
    if allow_save:
        tools.append(save_notes)
    else:
        instructions = instructions.rsplit("\n", 1)[0]  # drop the save_notes line
    return ResearchAgent(
        tools=tools,
        model=model,
        max_steps=8,
        instructions=instructions,
        final_answer_checks=[check_sources],
        code_block_tags="markdown",  # Gemini tends to write ```python blocks, not the default <code> tags
        name="ResearchBuddy",
    )


def main():
    # Windows consoles may not default to UTF-8, which the step logs need.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        agent = build_agent()
    except RuntimeError as e:
        sys.exit(str(e))
    try:
        print(agent.run(" ".join(sys.argv[1:]) or DEFAULT_QUESTION))
    except AgentError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
