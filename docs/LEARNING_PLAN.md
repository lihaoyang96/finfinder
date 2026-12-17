# FinFinder: hands-on build plan

Goal: you understand and own every part of FinFinder, with a focus on **how to wire an LLM into an application**: API calls, prompting, streaming, tool use, structured output, cost, and evaluation. Claude acts as a tutor and pair programmer, not the main author.

## The pair cycle (default for every step)

Every step is broken into small **loops** of 30–60 minutes. Each loop has a clear "done" check. Two kinds of loop alternate (ping-pong pairing):

**Loop A: Claude scaffolds, you drive**
1. **Frame** (Claude): the goal, the concept in a few sentences, the docs to skim, and the "done" check.
2. **Scaffold** (Claude): a file with function signatures, docstrings and `TODO(you)` markers. No solutions.
3. **Drive** (you): fill the TODOs. Use the hint ladder when stuck.
4. **Run** (you): run the script or tests until the "done" check passes.
5. **Review** (Claude): reads your `git diff`, gives ranked comments (must-fix / worth-it / style). Doesn't rewrite your code.
6. **Commit** (you): your own commit message, plus one line in `docs/journal.md`.

**Loop B: you specify, Claude drives, you review**
1. **Spec** (you): write what the next piece should do: a test, or a few bullet points with example input/output.
2. **Build** (Claude): implements exactly that spec, in small, readable code.
3. **Review** (you): read the diff line by line. Ask "why?" about anything unclear. Request changes.
4. **Commit** (you).

Loop A builds hands-on skill; loop B builds the equally important skill of specifying and reviewing code, which is how you'll work with AI tools day to day. Roughly 2 A-loops for every B-loop.

**To start a loop, say:** "Next loop" (Claude picks the next one from this plan) or "Loop B: <your spec>".

| Old label in the roadmap | Means |
|---|---|
| **You lead** | mostly A-loops, with lighter scaffolds |
| **Pair** | A and B alternate |
| **Claude leads** | mostly B-loops: you spec and review |

**Hint ladder.** Ask for the lowest level that unblocks you: 1 *concept* → 2 *direction* (which file/function/doc) → 3 *pseudo-code* → 4 *code*.

**Useful phrases:** "Hint level 2 only." · "Review my diff; don't rewrite it." · "Quiz me on X." · "Explain, don't change it."

**Answer key.** The current code (built by Claude) is your reference. Write your version first, *then* compare.

**Each step ends with:** it runs, a git commit written by you, and 3 lines in `docs/journal.md` (built / learned / confused me).

**Where to write code.** Small experiments go in `labs/` (one file per lab, e.g. `labs/l1_hello.py`). When a lab's idea is solid, you apply it to FinFinder itself.

**Cost tip.** Use `claude-haiku-5-5` for lab experiments (very cheap) and the app's model (`claude-sonnet-5-5`, set in `.env`) for FinFinder. Print `response.usage` in every lab so you always see what a call cost.

---

## Roadmap at a glance

| # | Step | Mode | Main skill |
|---|---|---|---|
| 0 | Set up and read the code | You lead | git, env, code reading |
| L1 | First API call | You lead | SDK, response anatomy, errors, cost |
| L2 | Conversations and system prompts | You lead | message history, prompt design |
| L3 | Streaming replies into the UI | You lead | streaming, Streamlit |
| C1 | Tests for the scoring engine | You lead | pytest (non-LLM foundation) |
| L4 | Tool use from scratch, then fix FinFinder's loop | You lead | tool calling, agent loops |
| L5 | Structured outputs | Pair | schemas, Pydantic, reliable JSON |
| L6 | Prompting FinFinder well | You lead | grounding, guardrails, thinking/effort |
| L7 | Cost and speed | Pair | token counting, prompt caching, model choice |
| L8 | Evaluating the agent | Pair | simulated users, automated checks, LLM-as-judge |
| L9 | FinFinder as an MCP server | Pair | Model Context Protocol, reusable tools |
| C2 | Own the data | You lead | data quality, JSON Schema |
| C3 | Save sessions to the database | Pair | SQL, privacy |
| C4 | Ship it *(optional)* | Pair | CI, secrets, deployment |

Roughly 2 sessions of 2–3 hours per week → 8–10 weeks. Steps 0–L4 should be done in order; the rest can be reordered.

---

## 0. Set up and read the code (1 session) — *You lead*

- [ ] `git init`; first commit of the current code. Learn `status`, `add`, `commit`, `log`, `diff`, `branch`.
- [ ] Credentials: run `ant auth login` (browser sign-in, no key to copy), **or** put an API key in `.env`.
- [ ] In the `finfinder` conda env: run `scripts/init_db.py`, `scripts/demo_profiles.py`, then the chat UI. Do 3 chats, one per banking style.
- [ ] Read in order: `DESIGN.md` → `profile.py` → `scoring.py` → `agent/tools.py` → `agent/loop.py` → `app.py`.
- [ ] Draw on paper: user message → Streamlit → `chat_turn` → API → tool call → engine → API → reply.

**Check yourself:** ask Claude to quiz you with 5 questions.

## L1. Your first API call (1 session) — *You lead*

Build `labs/l1_hello.py`:
- [ ] Create a client, send one message with `client.messages.create(model=..., max_tokens=..., messages=[...])`.
- [ ] Print and understand every part of the response: `content` (a *list of blocks*, each with a `type`), `stop_reason`, `usage` (input/output tokens), `model`, `_request_id`.
- [ ] Compute the cost of the call from `usage` and the model's price per million tokens.
- [ ] Trigger errors on purpose (bad model name, missing key, tiny `max_tokens`) and handle them with specific exceptions: `anthropic.AuthenticationError`, `NotFoundError`, `RateLimitError`, `APIStatusError`, `APIConnectionError`. Note what `stop_reason: "max_tokens"` looks like.

**Questions you should be able to answer:** Why is `content` a list? What does the SDK retry automatically? What's the difference between input and output tokens, and which costs more?

## L2. Conversations and system prompts (1 session) — *You lead*

- [ ] `labs/l2_chat.py`: a terminal chat loop. Discover that the API is **stateless**: you must send the whole history every time.
- [ ] Add a `system` prompt. Write 3 versions of a short "FinFinder greeter" prompt (terse, friendly, strict rules) and compare replies to the same 5 user messages. Save results in your journal.
- [ ] Try making the model *start* its reply with given text (an "assistant prefill"). It fails on current models: find out why and what replaces it (system-prompt instructions, structured outputs in L5).
- [ ] Read `agent/prompts.py`. Mark each rule: *why is it there? what goes wrong without it?*

**Skills:** message roles, history management, prompt iteration with side-by-side comparison.

## L3. Streaming (1 session) — *You lead*

- [ ] `labs/l3_stream.py`: use `client.messages.stream(...)`; print text as it arrives (`stream.text_stream`), then get the full message with `stream.get_final_message()`.
- [ ] Measure time-to-first-token vs. total time, streaming vs. not.
- [ ] **Apply to FinFinder:** make `app.py` type the reply out as it arrives (`st.write_stream`). Hard part: tool calls happen mid-stream; decide what the user sees while tools run.

**Skills:** streaming events, perceived latency, UI integration.

## C1. Tests for the scoring engine (2 sessions) — *You lead*

Why here: before changing the agent, you want a safety net under the engine it calls.
- [ ] `pip install pytest`; create `tests/test_scoring.py` with a tiny hand-made catalog (2 banks, 4 products) so expected numbers are easy to compute by hand.
- [ ] Test the rules in `DESIGN.md` §6: expired offers excluded; existing clients don't get new-client offers; no direct deposit → bonus $0 and listed in `blocked_bonuses`; `all_in_one` uses one bank group; `free_banking` never pays a fee it can't waive; QC clients only get banks that serve QC.
- [ ] Ask Claude for missing edge cases *after* yours pass.

## L4. Tool use: build it, then fix FinFinder's (2–3 sessions) — *You lead*

The core skill: how an LLM "does things".
- [ ] `labs/l4_tools.py`, **without looking at `loop.py`**: one toy tool `get_rate(bank: str)` backed by a Python dict. Write the tool spec (name, description, JSON Schema), call the API, detect `stop_reason == "tool_use"`, run the function, send back a `tool_result` with the matching `tool_use_id`, loop until the model answers.
- [ ] Add a second tool and ask a question that needs both. Observe **parallel tool calls**: all results must go back in *one* user message.
- [ ] Make a tool fail and return `is_error: true`. Watch the model recover.
- [ ] Experiment: try to *force* a tool call with `tool_choice`. On current models only `auto` (and `none`) work; the fix is clearer descriptions and prompt instructions. Note what changes model behaviour most: the tool description, the system prompt, or the user message?
- [ ] Now read `agent/loop.py` and find its gaps. Hints: what if `stop_reason` is `max_tokens` or `refusal`? Is `max_tokens=1500` enough? What happens on a network error? Fix them yourself and add tests with a fake LLM.
- [ ] Rewrite your lab with the SDK's **Tool Runner** (`@beta_tool` + `client.beta.messages.tool_runner`). Compare: what does it do for you, and when would you still write the loop by hand?
- [ ] Add a new FinFinder tool, `compare_products(product_ids)`: spec, dispatcher branch, engine function, test.

**Skills:** tool schemas, the agent loop, error recovery, why "the LLM talks, the engine decides".

## L5. Structured outputs (1–2 sessions) — *Pair*

- [ ] `labs/l5_extract.py`: turn free text ("I'm in Toronto with ~$20k saved, I don't want to switch banks often") into a `ClientProfile` Pydantic model using `client.messages.parse(...)`.
- [ ] Compare three ways to get reliable JSON: asking nicely in the prompt, a tool with `strict: true`, and structured outputs. Which fails how often? Run each 20 times and count.
- [ ] Decide (and justify in your journal) whether FinFinder should use extraction instead of, or alongside, the `update_profile` tool.

**Skills:** schemas as contracts, validation, choosing the right reliability mechanism.

## L6. Prompting FinFinder well (2 sessions) — *You lead*

- [ ] Write 10 tricky user messages (offers a SIN, asks "which ETF?", lives in Nunavut, contradicts an earlier answer, writes in French, asks for a rate the tools didn't return).
- [ ] Run them, note failures, edit `prompts.py` one change at a time, rerun. Keep a before/after table.
- [ ] Write a **grounding check** in Python: every `$` amount or `%` in a reply must appear in a tool result from the same turn. Run it on every reply in dev mode.
- [ ] Try adaptive thinking and different `effort` levels (`output_config={"effort": ...}`) on the same conversation: quality vs. latency vs. cost.

**Skills:** iterative prompt engineering, guardrails in code (not just in prompts), reasoning settings.

## L7. Cost and speed (1–2 sessions) — *Pair*

- [ ] Use `client.messages.count_tokens(...)` to measure FinFinder's fixed overhead (system prompt + tool specs) and the cost of a typical full conversation.
- [ ] Add **prompt caching** on the system prompt and tools; check `usage.cache_read_input_tokens` on the second request. If it stays 0, find out why (hint: minimum cacheable length, or something in the prefix that changes every call).
- [ ] Run the same 3 conversations on Haiku 5.5, Sonnet 5.5 and Opus 5.5. Table: cost, latency, quality notes. Pick a model and justify it.

**Skills:** token economics, caching, model selection with evidence.

## L8. Evaluating the agent (2 sessions) — *Pair*

- [ ] Design 10 test personas (incl. the tricky ones from L6).
- [ ] Claude helps you build `evals/run_evals.py`: a second Claude plays the client from a persona card and chats with FinFinder automatically.
- [ ] You write the checks: grounding check from L6, disclaimer present, required questions asked, no sensitive data stored, recommendation matches the persona's style.
- [ ] Add one **LLM-as-judge** check (e.g. "was the explanation clear for a newcomer?") and test how often it agrees with you on 10 hand-graded transcripts.
- [ ] Make every future prompt change pass the eval before you commit it.

**Skills:** regression testing for LLM apps, simulated users, judging the judge.

## L9. FinFinder as an MCP server (2 sessions) — *Pair*

Prerequisite: L4. An MCP tool is a normal tool (name, description, input schema) plus a standard way for *other* AI apps to discover and call it.

- [ ] **Concept loop:** read the MCP introduction at modelcontextprotocol.io. In your journal, explain in your own words: host vs. client vs. server; tools vs. resources vs. prompts; the stdio vs. HTTP transports.
- [ ] **Build loop (A):** `pip install "mcp[cli]"`; create `src/finfinder/mcp_server.py` exposing two tools with the official Python SDK: `search_products(province, role, ...)` and `build_bundles(profile)`. They call the *same* `scoring.py` functions as the chat. No engine logic is duplicated.
- [ ] **Inspect loop:** run the server under the MCP Inspector (`mcp dev`), call each tool by hand, and check the inputs and outputs look right.
- [ ] **Connect loop:** register the server in Claude Desktop or Claude Code, then ask "I'm in Ontario with $20k saved and don't want to move money around; where should I open a savings account?" Watch Claude discover and call your tools.
- [ ] **Compare loop (B):** spec a resource (e.g. `offers://live`, the current offer list with "as of" dates) and let Claude build it; you review.
- [ ] **Journal:** what changed between `tools.py` (in-process tools) and the MCP server? When would you choose each? What new risks appear when any AI app can call your tools (input validation, rate limits, stale data, disclaimers)?
- [ ] *Stretch:* run the server over HTTP and call it from the Messages API's MCP connector instead of your own loop.

**Skills:** MCP servers, designing tools for reuse across apps, the trade-offs of exposing your logic to other agents.

## C2. Own the data (1–2 sessions) — *You lead*

- [ ] Verify 5 offers in `data/seed_offers.json` on the banks' own sites; fix the RBC placeholder fee; update `verification_status`.
- [ ] Write `scripts/validate_seed.py` using `jsonschema` against `schemas/product.schema.json`.
- [ ] Rebuild the DB, rerun the demo and evals: what changed, and why?

## C3. Save sessions to the database (2 sessions) — *Pair*

- [ ] Claude scaffolds `storage.py` (signatures + docstrings); you implement saving sessions, profiles, messages and recommendations (tables already exist in `db/schema.sql`).
- [ ] Add "delete my data" (PIPEDA / Law 25), with tests on a temporary database.

## C4. Ship it (optional) — *Pair*

- [ ] Private GitHub repo + GitHub Actions running tests (and a small eval subset).
- [ ] Deploy to Streamlit Community Cloud with the API key as a secret; 3 friends try it; log feedback.

---

## Progress log

| Step | Started | Done | Note |
|---|---|---|---|
| 0 Setup | | | |
| L1 First call | | | |
| L2 Conversations | | | |
| L3 Streaming | | | |
| C1 Engine tests | | | |
| L4 Tool use | | | |
| L5 Structured outputs | | | |
| L6 Prompting | | | |
| L7 Cost and speed | | | |
| L8 Evals | | | |
| L9 MCP server | | | |
| C2 Data | | | |
| C3 Storage | | | |
| C4 Ship | | | |
