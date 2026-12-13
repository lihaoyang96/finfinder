"""L1, loop A: your first Claude API call.

Goal: send one message, then understand every part of what comes back and what it cost.

Run (inside the finfinder env, from the project folder):
    python labs/l1_hello.py

Done when the script prints, for one question:
    - the reply text
    - stop_reason
    - input and output tokens
    - the cost of the call in USD (to 6 decimal places)
    - the request id

Docs to skim first:
    - Messages API overview:  https://platform.claude.com/docs/en/api/messages
    - Python SDK README:      https://github.com/anthropics/anthropic-sdk-python
"""
import os
from pathlib import Path

import anthropic

# --- setup (done for you) ------------------------------------------------------
# Load ANTHROPIC_API_KEY from the project's .env (same idea as app.py).
_env = Path(__file__).resolve().parents[1] / ".env"
if _env.exists():
    for line in _env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

MODEL = os.getenv("LAB_MODEL", "claude-haiku-5-5")  # cheap model for experiments

# USD per 1 million tokens for claude-haiku-5-5 (prompts up to 100K tokens).
PRICE_INPUT_PER_M = 0.10
PRICE_OUTPUT_PER_M = 0.50


# --- your code -----------------------------------------------------------------
def ask(client: anthropic.Anthropic, question: str):
    """Send `question` as a single user message and return the full response object.

    TODO(you):
      - call client.messages.create(...) with model, max_tokens and messages
      - messages is a list of {"role": ..., "content": ...} dicts
      - pick a max_tokens value and write a comment on why you chose it
    """
    raise NotImplementedError


def reply_text(response) -> str:
    """Return only the text of the reply.

    TODO(you):
      - response.content is a LIST of blocks, not a string. Each block has a .type.
      - keep only the blocks whose type is "text" and join their .text
      - question for your journal: what other block types could appear, and when?
    """
    raise NotImplementedError


def cost_usd(response) -> float:
    """Return what this call cost in USD, using response.usage and the prices above.

    TODO(you): find the token counts on response.usage and apply the prices.
    """
    raise NotImplementedError


def main():
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    question = "In two sentences: what is a high-interest savings account in Canada?"

    # TODO(you): call ask(), then print the five things listed under "Done when".
    # Tip: also try print(response) once, to see the whole object.
    raise NotImplementedError


if __name__ == "__main__":
    main()
