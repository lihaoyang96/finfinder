# FinFinder learning log

Maintained by Claude during our sessions; add your own notes anywhere. Newest entries at the top of each section.
For the plan itself see [LEARNING_PLAN.md](LEARNING_PLAN.md).

Sections: [Principles](#principles-product-agents-leadership) · [ML → LLM map](#from-classical-ml-to-llm-apps) · [Learnings](#learnings) · [Mistakes and fixes](#mistakes-and-fixes) · [Decisions](#decisions) · [Key changes](#key-changes) · [Open questions](#open-questions)

---

## Principles (product, agents, leadership)

The transferable lessons, phrased so you can reuse them with a team. Each came from something concrete in FinFinder.

| # | Principle | What it means in practice | Where we learned it |
|---|---|---|---|
| P1 | **The LLM talks, the engine decides.** | Put the LLM at the edges (understanding the user, explaining results) and keep anything that must be exact, auditable or regulated in deterministic code. In FinFinder all money maths is Python; Claude only chooses tools and explains. | Architecture walkthrough (2026-12-16) |
| P2 | **Guardrails belong in code, not only in prompts.** | A prompt rule can be ignored; a code rule can't. `build_bundles` refuses until `confirm_profile` succeeds, so the "confirm first" step can't be skipped. | The 7 tools (2026-12-16) |
| P3 | **Know what your cost multiplies by.** | Per user, per turn, per document, or per batch? Moving work from "per user" to "per batch" (weekly refresh instead of live search) turns a cost that grows with success into a fixed one. | Live rates discussion (2026-12-19) |
| P4 | **Models know the past, not the present.** | Fast-changing facts (prices, rates, inventory, policies) need a data pipeline with freshness dates; slow-changing knowledge can come from the model. Show "as of" dates to users. | L1 run 3 (2026-12-19) |
| P5 | **LLM failures are often silent.** | A truncated answer, an empty reply, a failed web search: all return "success" (HTTP 200). Check `stop_reason` and block types, log them, and monitor. Classic try/except isn't enough. | L1 runs 1–2 (2026-12-19) |
| P6 | **Put a human where errors are expensive.** | Automate the gathering (searching, extracting, diffing) and keep a person on the approval of what reaches customers. Cheap to run, safe to trust. | L10 design (2026-12-19) |
| P7 | **Start simple; add autonomy only when needed.** | Single call → fixed workflow → agent. FinFinder's chat is an agent because the conversation is open-ended; the offer refresh is a workflow because its steps are known. | Plan design (2026-12-19) |
| P8 | **Tools are how you connect AI to your systems; MCP is how you share them.** | Build tools inside one app first. Turn them into MCP servers when several apps or teams should reuse them. | MCP discussion (2026-12-16) |

## From classical ML to LLM apps

How concepts you know from tree ensembles, clustering and neural nets map onto LLM applications. Extend this as you go.

| Classical ML | LLM application | What's different |
|---|---|---|
| Train a model on your data | Use a pre-trained model; steer it with **prompts, tools and context** | No training loop. "Feature engineering" becomes deciding what context and tools to give the model. |
| Hold-out validation set, metrics (AUC, RMSE) | **Eval set** of realistic conversations + automated checks + LLM-as-judge (L8) | Outputs are text, so "correct" needs rubrics; the eval set is effectively your product spec. |
| Deterministic predictions | **Non-deterministic** outputs; same input can give different answers | Test with many runs and score rates, not single examples. |
| Feature store / training data quality | **Tool and data quality**: the catalog, its freshness, its sources | Garbage in still means garbage out, but now at answer time. |
| Model drift → retrain | **Stale data** → refresh pipeline (L10); model upgrades → re-run evals | You don't retrain; you update data and re-check prompts on new models. |
| Inference cost ≈ fixed compute | **Per-call cost** in tokens; output 5× input on Haiku 5.5 | Cost scales with usage and conversation length; design for it (S4). |
| Hyperparameters | `max_tokens`, effort/thinking level, model choice, prompt wording | `max_tokens` is a safety ceiling, not a quality knob. |
| Model card / explainability (SHAP) | **Grounding and citations**: every number traced to a tool result and source | Explainability comes from architecture (P1), not from inspecting weights. |
| Pipeline (ETL → model → scores) | **Workflow** (fixed steps) vs. **agent** (model chooses steps) | Agents trade predictability for flexibility; choose deliberately (P7). |

---

## Learnings

### LLM API basics

| Date | Learning | Where it came from |
|---|---|---|
| 2026-12-19 | **Cost should scale with what you control.** Searching the web inside every chat costs per user (100 users ≈ $5/week, 10,000 ≈ $500/week). A weekly refresh job costs the same regardless of users (~17 banks × 2 searches ≈ $0.34/week + tokens). Ask "what does this cost multiply by?" before adding an LLM feature. | Discussing live bank rates (→ L10) |
| 2026-12-19 | **Claude can search the web** with a server-side tool (`web_search_...`): Anthropic runs the search, Claude cites sources. Costs $10 per 1,000 searches **plus** tokens (results count as input). Search errors come back inside a successful (200) response, not as exceptions. | Discussing live bank rates |
| 2026-12-19 | **The model doesn't know current rates.** Its knowledge stops at its training date; asked for "all HISA rates", it honestly refused and gave a vague range. Slow-changing facts (what CDIC covers) are fine from the model; fast-changing facts (rates, promos) need a data source. This is why FinFinder reads rates from a database. | L1, run 3 |
| 2026-12-19 | **Thinking uses up `max_tokens` and is hidden.** On a harder question the model reasoned first in a `thinking` block. Its content is hidden by default (empty string) but billed. With `max_tokens=100` all tokens went to thinking → no text block → empty reply. Harder questions need a higher limit. | L1, run 2 |
| 2026-12-19 | **`max_tokens` is a hard cutoff the model can't see.** It doesn't make answers shorter; it chops them. Control length in the prompt ("in two sentences"), set `max_tokens` as a generous safety ceiling (you only pay for tokens used), and always check `stop_reason`. | L1, run 1 |
| 2026-12-19 | **Check `stop_reason` on every response.** `"max_tokens"` returns HTTP 200 and no exception; only `stop_reason` tells you the answer is incomplete. In an agent, a cut-off *tool call* means broken JSON arguments. | L1 |
| 2026-12-19 | **Output tokens cost 5× input** (Haiku 5.5: $0.10 vs $0.50 per million). Cost = input × in-price + output × out-price. First call: 29 in + 20 out ≈ $0.000013. | L1 |
| 2026-12-19 | **API billing is separate from a Claude.ai subscription.** Creating a key is free; usage is prepaid pay-as-you-go. Set a spend limit in the Console. Whole learning plan ≈ $5–20. | Getting an API key |
| 2026-12-16 | **`response.content` is a list of blocks** (`text`, `thinking`, `tool_use`, …), each with a `.type`. Always filter by type, never assume one text string. | L1 scaffold |

### How FinFinder works

| Date | Learning |
|---|---|
| 2026-12-16 | **The LLM lives in exactly one place:** `_call_llm()` in `agent/loop.py`. Everything else (the 7 tools, profile, scoring, catalog, UI) is deterministic Python. |
| 2026-12-16 | **Tools are functions your code lets the model *request*.** The model picks the tool and arguments; your code runs it. Waiter (Claude) vs. kitchen (tools). None of the 7 tools contain AI. |
| 2026-12-16 | **Tools standardise the model's *output* (actions as JSON), not the prompt.** The system prompt sets behaviour; tools give machine-readable action requests; structured outputs (L5) give JSON without an action. |
| 2026-12-16 | **The 7 tools:** collect (`update_profile`, `get_missing_fields`), confirm (`get_profile`, `confirm_profile`), recommend (`search_products`, `build_bundles`), explain (`get_offer_details`). `build_bundles` refuses until `confirm_profile` succeeds: a guardrail in code, not just in the prompt. |
| 2026-12-16 | **Two kinds of memory.** `messages` = what Claude sees (resent every call; the API is stateless). `Session` = the real state (profile, confirmed flag), changed only by `run_tool()`. Claude can't fake the profile. |
| 2026-12-16 | **One user message can mean several API calls:** each tool call is a round trip (max 8 rounds in `loop.py`). |
| 2026-12-16 | **MCP vs. tool calling.** Tool calling = how a model uses tools inside your app. MCP (Model Context Protocol) = a standard so tools can be shared *between* apps (Claude Desktop, other agents). FinFinder doesn't need MCP until other apps should use its engine (→ L9). |

### Environment and tools

| Date | Learning |
|---|---|
| 2026-12-12 | **Git is local until you push.** `commit` saves history on your machine; `push` sends it to GitHub. `remote add` names a URL (`origin`); `remote set-url` changes it. |
| 2026-12-12 | **Merge conflicts:** "both added" means both sides created the same file. During a merge, `--ours` = your local branch, `--theirs` = what you pulled. `git merge --abort` undoes a half-finished merge. |
| 2026-12-07 | **Several Pythons on one machine.** `python` → first on PATH (Anaconda base 3.9.7); `py` → Windows launcher, picks the newest python.org install (3.15.2); conda envs aren't visible to `py`. Always check `python --version` before `pip install`. |
| 2026-12-07 | **`conda activate` does nothing in PowerShell** unless conda was initialised for it (`conda init powershell` + a script execution policy). Workaround without changing Windows settings: `cmd /k "...\Scripts\activate.bat finfinder"`, or VS Code's "FinFinder (conda)" terminal profile. |
| 2026-12-06 | **Project environment:** conda env `finfinder` on Python 3.11.18; Streamlit dropped support for 3.9.7, so the old base Python can't run the app. |

---

## Mistakes and fixes

| Date | What went wrong | Cause | Fix / lesson |
|---|---|---|---|
| 2026-12-19 | L1 reply printed as if complete, though cut off | Code detected `max_tokens` but printed the text anyway | Don't show a cut-off answer as normal; show a message or retry |
| 2026-12-19 | L1 reply empty, 100 tokens billed | `max_tokens=100`; all of it spent on hidden thinking | Raise the ceiling (e.g. 4000); print block types to see what came back |
| 2026-12-19 | L1 reply cut off mid-word | `max_tokens=20`, then `1000` for a 3-part question with thinking | `max_tokens` is a ceiling, not a length control |
| 2026-12-19 | Asked the model to "list all rates in Canada" | Expected live data from a model with a training cutoff | Use tools / a database / a refresh job for current facts |
| 2026-12-19 | `Invalid or missing API key` | `.env` still had `your-key-here`; the edit was never saved | Save with Ctrl+S (● on the tab = unsaved); check the right file (`.env`, not `.env.example`) |
| 2026-12-12 | Push rejected (twice) | GitHub repo was created with a README, so histories differed; then the merge stopped on a README conflict | `git pull origin main --allow-unrelated-histories`, `git checkout --ours README.md`, `git add`, `git commit`, push. Next time create the GitHub repo **empty**. |
| 2026-12-12 | `error: remote origin already exists` | Typo in username on first `remote add` | `git remote set-url origin <correct-url>` |
| 2026-12-12 | Repo not visible on GitHub | `git init` + `commit` are local only | Create a GitHub repo, `remote add`, `push` |
| 2026-12-07 | VS Code terminal still on Python 3.9.7 | The "FinFinder (conda)" profile wasn't applied (old terminal / workspace not trusted); `conda activate` silent no-op in PowerShell | Pick the profile from the terminal ⌄ menu, trust the workspace, or use the `activate.bat` line |
| 2026-12-06 | `pip install streamlit` failed | Base Python 3.9.7 is explicitly excluded by Streamlit | Separate conda env on Python 3.11 |

---

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-19 | Added a **strategy track** (S1–S7) alongside the labs, each ending in an artifact for your team | You lead a team's AI roadmap; product and leadership skills matter as much as code |
| 2026-12-19 | **Live bank data enters only through a weekly refresh job** with human approval (L10), never via web search inside the chat | Cost scales with refresh frequency, not users; chat stays fast; every number verified before clients see it |
| 2026-12-16 | No MCP for now; add it as lab L9 after tool use | Only FinFinder's own chat uses its tools today |
| 2026-12-12 | **Pair cycle:** loop A (Claude scaffolds, you drive, Claude reviews) and loop B (you spec, Claude builds, you review), ~2:1 | Hands-on coding plus spec-and-review skills |
| 2026-12-12 | Code lives in GitHub repo `finfinder` (private), branch `main` | Backup, history, later CI |
| 2026-12-07 | VS Code as the editor; Claude app for pairing | Already configured: env, debugger, tests, notebooks |
| 2026-12-06 | Learning plan focused on LLM integration (labs L1–L10), Claude as tutor not author | Your goal: hands-on experience wiring an LLM into an app |
| 2026-12-06 | Labs use `claude-haiku-5-5` (cheap); FinFinder uses `claude-sonnet-5-5` | Keep experiment costs near zero |

---

## Key changes

| Date | Change | Files |
|---|---|---|
| 2026-12-19 | Strategy track S1–S7 added to the plan; Principles and ML→LLM map added to this log | `docs/LEARNING_PLAN.md`, `docs/LEARNING_LOG.md` |
| 2026-12-19 | Added L10 (weekly offer refresh agent) | `docs/LEARNING_PLAN.md` |
| 2026-12-19 | Started this log | `docs/LEARNING_LOG.md` |
| 2026-12-19 | **You:** completed L1 functions; added `stop_reason` check; tuned `max_tokens` | `labs/l1_hello.py` |
| 2026-12-16 | Added L9 (MCP server lab) | `docs/LEARNING_PLAN.md` |
| 2026-12-12 | **You:** `git init`, first commits, pushed to GitHub, resolved first merge conflict | repo |
| 2026-12-12 | Pair cycle written into the plan; L1 scaffold created | `docs/LEARNING_PLAN.md`, `labs/l1_hello.py` |
| 2026-12-07 | VS Code workspace (interpreter, conda terminal profile, pytest, Ruff), dev requirements, pytest config, `labs/` and `tests/` | `.vscode/`, `requirements*.txt`, `pyproject.toml`, `.gitignore` |
| 2026-12-06 | Learning plan created, then reworked around an LLM track | `docs/LEARNING_PLAN.md` |
| 2026-12-06 | 10-slide overview deck and its generator | `docs/FinFinder_Overview.pdf`, `scripts/make_overview_pdf.py` |
| 2026-12-06 | Conda env `finfinder` (Python 3.11); `app.py` reads `.env` and warns if the key is missing | `app.py`, `.env`, `.claude/launch.json` |
| 2026-12-05 | Original MVP built by a previous Claude session: design, schemas, seed data, engine, agent, Streamlit UI | everything else |

---

## Open questions

- `DESIGN.md` lists a `score_products` tool that `tools.py` never exposes. Keep it out, or add it? (revisit in L4)
- Is `max_tokens=1500` in `agent/loop.py` enough for a full recommendation with thinking? (L4)
- `loop.py` never checks `stop_reason` for `max_tokens` / `refusal`. (L4)
