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
    """
    return client.messages.create(
        model=MODEL,
        # Upper limit on OUTPUT tokens. The model also "thinks" before answering on
        # current models, and thinking counts toward this, so leave generous room.
        # If the limit is hit, stop_reason will be "max_tokens" and the text is cut off.
        max_tokens=1000,
        messages=[{"role": "user", "content": question}],
    )


def reply_text(response) -> str:
    """Return only the text of the reply.

    response.content is a LIST of blocks. Besides "text" you can see "thinking"
    (the model's reasoning) and "tool_use" (when tools are given, see L4).
    """
    return "".join(block.text for block in response.content if block.type == "text")


def cost_usd(response) -> float:
    """Return what this call cost in USD, using response.usage and the prices above.

    Output tokens include any thinking tokens, so they are billed too.
    """
    u = response.usage
    return (u.input_tokens * PRICE_INPUT_PER_M + u.output_tokens * PRICE_OUTPUT_PER_M) / 1_000_000


def main():
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    question = "In two sentences: what is a high-interest savings account in Canada? AND list all rates available in Canada, indicate which bank does not have CDIC"

    try:
        response = ask(client, question)
    except anthropic.AuthenticationError:
        print("Invalid or missing API key: check ANTHROPIC_API_KEY in .env")
        return
    except anthropic.NotFoundError:
        print(f"Unknown model: {MODEL}")
        return
    except anthropic.APIConnectionError:
        print("Network error: could not reach the API")
        return
    if response.stop_reason == "max_tokens":
        print("Need add more tokens")
    else:
        print("stop reason", response.stop_reason)
    print("Reply:      ", reply_text(response))
    print("Tokens:      input", response.usage.input_tokens, "| output", response.usage.output_tokens)
    print(f"Cost:        ${cost_usd(response):.6f}")
    print("Request id: ", response._request_id)  # quote this if you ever report a problem
    # Uncomment to see the whole response object:
    # print(response)


if __name__ == "__main__":
    main()
