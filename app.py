import os

from smolagents import GradioUI

from agent import build_agent


def build_ui(model=None):
    # Visitors to a Space can't reach its disk, so saving notes only makes sense locally.
    agent = build_agent(model=model, allow_save=not os.getenv("SPACE_ID"))
    # Every visitor shares this one agent, so clear its memory between questions.
    return GradioUI(agent, reset_agent_memory=True)


if __name__ == "__main__":
    try:
        ui = build_ui()
    except RuntimeError as e:
        raise SystemExit(str(e))
    # share=True is the GradioUI default; it would open a public link to an agent running code on this machine.
    ui.launch(share=False)
