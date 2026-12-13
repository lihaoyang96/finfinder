"""Minimal tool-calling loop.

Written for the Anthropic Messages API (`pip install anthropic`, set ANTHROPIC_API_KEY).
To use another provider, replace `_call_llm` and keep `run_tool` / TOOL_SPECS unchanged:
the specs are plain JSON Schema (OpenAI: wrap each as {"type": "function", "function": {..., "parameters": input_schema}}).
"""
from __future__ import annotations

import os

from .prompts import SYSTEM_PROMPT
from .tools import TOOL_SPECS, Session, run_tool

MODEL = os.getenv("FINFINDER_MODEL", "claude-sonnet-5-5")
MAX_TOOL_ROUNDS = 8


def _call_llm(messages: list):
    import anthropic  # imported lazily so the rest of the project runs without it
    client = anthropic.Anthropic()
    return client.messages.create(model=MODEL, max_tokens=1500, system=SYSTEM_PROMPT,
                                  tools=TOOL_SPECS, messages=messages)


def chat_turn(session: Session, messages: list, user_text: str) -> str:
    """Append the user's message, run tools until the model answers, return the reply text."""
    messages.append({"role": "user", "content": user_text})
    for _ in range(MAX_TOOL_ROUNDS):
        resp = _call_llm(messages)
        messages.append({"role": "assistant", "content": resp.content})
        tool_uses = [b for b in resp.content if b.type == "tool_use"]
        if not tool_uses:
            return "".join(b.text for b in resp.content if b.type == "text")
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": t.id, "content": run_tool(session, t.name, t.input)}
            for t in tool_uses
        ]})
    return "Sorry, I got stuck working that out. Could you rephrase?"
