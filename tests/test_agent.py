from types import SimpleNamespace

import pytest
import requests
from smolagents import ChatMessage, Model

import agent as agent_module
from app import build_ui


class ScriptedModel(Model):
    """Replays fixed replies, so the agent loop runs without a token."""

    def __init__(self, *replies):
        super().__init__(model_id="scripted")
        self.replies = list(replies)
        self.prompts = []

    def generate(self, messages, **kwargs):
        self.prompts.append(messages)
        return ChatMessage(role="assistant", content=self.replies.pop(0))


def code(body):
    return f"Thought: go.\n```python\n{body}\n```"


LINKS = [f"https://example.com/{i}" for i in range(3)]


def test_agent_runs_tools_then_answers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    model = ScriptedModel(
        code(f"print(save_notes('t', 'hello'))\nprint({LINKS})"),
        code("final_answer('no sources')"),
        code(f"final_answer('done ' + ' '.join({LINKS}))"),
    )
    agent = agent_module.build_agent(model=model)
    assert agent.run("q").startswith("done")
    assert (tmp_path / "notes" / "t.md").exists()
    assert "Saved notes to notes/t.md" in str(model.prompts[1])
    assert "Cite at least 3" in str(model.prompts[2])  # the rejected answer is explained to the model
    assert "Never invent papers" in agent.system_prompt


def memory_with(text):
    return SimpleNamespace(steps=[SimpleNamespace(), SimpleNamespace(observations=text)])


def test_check_sources_accepts_tool_links():
    answer = f"See [a]({LINKS[0]}), {LINKS[1]}. Also **{LINKS[2]}**"
    assert agent_module.check_sources(answer, memory_with("\n".join(LINKS)))


def test_check_sources_rejects_invented_link():
    with pytest.raises(ValueError, match="did not come from your tools"):
        agent_module.check_sources(" ".join(LINKS), memory_with(" ".join(LINKS[:2])))


def test_check_sources_allows_greeting_only_before_searching():
    assert agent_module.check_sources("Hello! What should I research?", memory_with(""))
    with pytest.raises(ValueError, match="at least 3"):
        agent_module.check_sources("Hello!", memory_with(LINKS[0]))
    with pytest.raises(ValueError, match="at least 3"):
        agent_module.check_sources("long answer " * 50, memory_with(""))


def test_running_out_of_steps_warns():
    agent = agent_module.build_agent(model=ScriptedModel(code("x = 1"), "From memory."))
    assert agent.run("q", max_steps=1).startswith("**Warning: I ran out of steps")


def test_web_search_needs_serpapi_key(monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", "x")
    assert "web_search" in agent_module.build_agent(model=ScriptedModel()).tools


def test_web_search_failure_is_text_without_key(monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", "secret")
    tool = agent_module.build_agent(model=ScriptedModel()).tools["web_search"]

    def offline(*args, **kwargs):
        raise requests.ConnectionError("/search.json?api_key=secret")

    def out_of_quota(*args, **kwargs):
        return SimpleNamespace(status_code=429, json=lambda: {"error": "out of searches"})

    for fake_get in (offline, out_of_quota):
        monkeypatch.setattr(requests, "get", fake_get)
        out = tool(query="x")
        assert "Web search failed" in out and "secret" not in out


def test_agent_config(monkeypatch):
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    agent = agent_module.build_agent(model=ScriptedModel())
    assert agent.max_steps == 8
    assert set(agent.tools) == {"search_arxiv", "search_wikipedia", "save_notes", "final_answer"}


@pytest.mark.parametrize("variable", ["RENDER", "SPACE_ID"])
def test_hosted_agent_cannot_save(monkeypatch, variable):
    monkeypatch.setenv(variable, "true")
    agent = build_ui(ScriptedModel()).agent
    assert "save_notes" not in agent.tools
    assert "save_notes" not in agent.system_prompt


@pytest.fixture
def no_keys(monkeypatch):
    monkeypatch.setattr(agent_module, "load_dotenv", lambda: None)
    for name in ("GEMINI_API_KEY", "HF_TOKEN", "MODEL_ID"):
        monkeypatch.delenv(name, raising=False)


def test_missing_key_is_explained(no_keys):
    with pytest.raises(RuntimeError, match="No API key found"):
        agent_module.build_model()


def test_gemini_is_preferred(no_keys, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_x")
    assert agent_module.build_model().model_id == agent_module.HF_MODEL
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert agent_module.build_model().model_id == agent_module.GEMINI_MODEL


def test_ui_builds():
    assert build_ui(ScriptedModel()).create_app().title == "Researchbuddy"
