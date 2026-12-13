"""FinFinder chat UI (Streamlit).

Run:  streamlit run app.py
Needs: pip install streamlit anthropic, and ANTHROPIC_API_KEY in your environment (or a .env you load yourself).
"""
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

# Load KEY=value lines from .env (if present) without overriding variables already set.
_env = ROOT / ".env"
if _env.exists():
    for line in _env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from finfinder import catalog as cat                 # noqa: E402
from finfinder.agent.loop import chat_turn           # noqa: E402
from finfinder.agent.tools import Session            # noqa: E402

st.set_page_config(page_title="FinFinder", page_icon="🍁")
st.title("FinFinder")
st.caption("Find where to open chequing, savings and investing accounts in Canada. "
           "General information, not financial advice. We never ask for account numbers or your SIN.")

if not os.environ.get("ANTHROPIC_API_KEY") or os.environ["ANTHROPIC_API_KEY"] == "your-key-here":
    st.warning("No Anthropic API key found. Copy `.env.example` to `.env`, put your key in "
               "`ANTHROPIC_API_KEY=...`, then restart the app.")
    st.stop()

if "session" not in st.session_state:
    st.session_state.session = Session(cat.load_from_db())
    st.session_state.messages = []      # raw API messages (incl. tool calls)
    st.session_state.transcript = [("assistant", "Hi! I'm FinFinder. I'll ask a few quick questions about how you bank, "
                                                 "then suggest where to open each account. Which province do you live in?")]

with st.sidebar:
    st.subheader("Profile so far")
    st.json({k: v for k, v in st.session_state.session.profile.items() if v not in (None, [], {}, "")})
    if st.button("Start over"):
        for k in ("session", "messages", "transcript"):
            st.session_state.pop(k, None)
        st.rerun()

for role, text in st.session_state.transcript:
    st.chat_message(role).markdown(text)

if prompt := st.chat_input("Type your answer…"):
    st.session_state.transcript.append(("user", prompt))
    st.chat_message("user").markdown(prompt)
    if not st.session_state.messages:
        # seed the model with the greeting it "said"
        st.session_state.messages.append({"role": "user", "content": "(client opened the chat)"})
        st.session_state.messages.append({"role": "assistant", "content": st.session_state.transcript[0][1]})
    with st.spinner("Thinking…"):
        reply = chat_turn(st.session_state.session, st.session_state.messages, prompt)
    st.session_state.transcript.append(("assistant", reply))
    st.chat_message("assistant").markdown(reply)
