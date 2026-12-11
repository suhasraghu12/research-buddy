import os

from smolagents import GradioUI

from agent import build_agent


def build_ui(model=None):
    # Visitors can't reach a server's disk, so saving notes only makes sense locally. Render sets RENDER.
    agent = build_agent(model=model, allow_save=not (os.getenv("RENDER") or os.getenv("SPACE_ID")))
    # Every visitor shares this one agent, so clear its memory between questions.
    return GradioUI(agent, reset_agent_memory=True)


if __name__ == "__main__":
    try:
        ui = build_ui()
    except RuntimeError as e:
        raise SystemExit(str(e))
    # share=True is the GradioUI default; it would open a public link to an agent running code on this machine.
    # Render sets PORT and only reaches apps that listen on 0.0.0.0. Elsewhere, Gradio uses its local defaults.
    server = {"server_name": "0.0.0.0", "server_port": int(os.environ["PORT"])} if os.getenv("RENDER") else {}
    ui.launch(share=False, **server)
