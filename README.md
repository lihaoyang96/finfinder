# FinFinder (MVP)

A chat agent that recommends **where to open chequing, savings and investing accounts in Canada**,
based on a client's profile and current offers. No connection to real bank accounts in the MVP.

**Start with `docs/DESIGN.md`**: scope, personas, architecture, data model, agent flow, scoring, compliance, roadmap.

## Project layout

```
finfinder/
├─ docs/DESIGN.md                    design: data model, agent flow (Mermaid diagrams), scoring, compliance
├─ schemas/
│  ├─ client_profile.schema.json     what the agent collects in chat
│  ├─ product.schema.json            institutions / products / offers catalog
│  └─ recommendation.schema.json     what the engine returns
├─ db/schema.sql                     SQLite tables (portable to Postgres)
├─ data/seed_offers.json             17 institutions, 19 products, 13 offers, as of 2026-12-05 (UNVERIFIED)
├─ src/finfinder/
│  ├─ catalog.py                     load catalog from JSON or SQLite
│  ├─ profile.py                     profile defaults, required slots, sensitive-field guard
│  ├─ scoring.py                     eligibility, 12-month value, bundling per banking style
│  └─ agent/
│     ├─ prompts.py                  system prompt
│     ├─ tools.py                    tool specs (JSON Schema) + dispatcher
│     └─ loop.py                     tool-calling loop (Anthropic API; swap _call_llm for another provider)
├─ scripts/
│  ├─ init_db.py                     build db/finfinder.db from schema + seed
│  └─ demo_profiles.py               run the engine on 3 sample clients (no LLM needed)
├─ app.py                            Streamlit chat UI
└─ requirements.txt
```

## Set up on Windows (Anaconda Prompt)

```bat
cd %USERPROFILE%\Desktop\finfinder
conda create -n finfinder python=3.11 -y
conda activate finfinder

:: 1. Engine only (standard library, no installs needed)
python scripts\init_db.py
python scripts\demo_profiles.py

:: 2. Chat UI + LLM
pip install -r requirements.txt
set ANTHROPIC_API_KEY=your-key-here
streamlit run app.py
```

Step 1 should print three sample clients (rate chaser in ON, free-banking newcomer in BC,
all-in-one in QC) with their recommended bundles and 12-month values.

## Before showing this to real clients

1. **Verify every offer** in `data/seed_offers.json` on the institution's own site, then set
   `verification_status` to `verified_bank_site`. Several sources already disagree (EQ Bank rates,
   Wealthsimple rates, Simplii and Scotiabank promos): see each entry's `notes`.
2. Replace the placeholder RBC monthly fee (marked in `notes`).
3. Check provincial availability (e.g. which online banks serve Quebec) and fill `provinces` / `excluded_provinces`.
4. Re-run `python scripts\init_db.py` after editing the seed.

## Design in one paragraph

The LLM talks; the engine decides. The agent fills a structured profile through conversation
(`update_profile`), confirms it with the client, then calls `build_bundles`, which filters eligible
products, scores each on 12-month dollar value (promo + regular interest, feasible bonuses, minus
fees) plus a style-specific effort penalty, and assembles bundles under the client's institution limit
(one bank group for all-in-one). The LLM explains the result and may only quote numbers that come
back from tools, each with its source and "as of" date.
