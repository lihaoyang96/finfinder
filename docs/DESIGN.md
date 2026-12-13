# FinFinder — MVP Design

*Canadian day-to-day banking offer finder. Draft v0.1, 2026-12-05.*

## 1. What FinFinder does

A client chats with FinFinder. It learns how they bank, then recommends **where to open each product**
(chequing, savings / HISA, investing account) using **current Canadian offers**, and explains why.

MVP boundaries:

| In scope | Out of scope (MVP) |
|---|---|
| Chat UI, profile built from conversation | Connecting to real bank accounts (no Open Banking / Plaid / Flinks) |
| Offer database curated by you, with source + "as of" date | Automatic scraping of bank sites (manual / semi-manual refresh first) |
| Deterministic scoring engine + LLM explanation | Security-level advice (which ETF/stock to buy) |
| Chequing, savings/HISA, hybrid, brokerage/robo account *placement* | Credit cards, mortgages, loans (phase 2 candidates) |
| Registered wrappers as account types (TFSA, RRSP, FHSA) | Tax optimisation beyond simple rules of thumb |

## 2. Client types (personas)

The style is a profile field, not a separate product. Every persona flows through the same engine with different weights.

| Style | Who | What "best" means | Engine behaviour |
|---|---|---|---|
| `rate_chaser` | Happy to move money around for promos and bonuses | Highest 12-month net value | Multi-institution bundles allowed; promo rates and cash bonuses weigh heavily; low effort penalty; surfaces promo **end dates** and a "next move" reminder |
| `free_banking` | Wants $0 fees, little hassle | Zero fees, decent ongoing rate | Hard filter on $0 monthly fee (or a waiver they already meet); prefers ongoing rate over short promos; moderate effort penalty |
| `all_in_one` | Wants everything in one place | Convenience, one login | Bundles must be at one institution (or one bank + its brokerage arm); branch access weighted when asked |
| Flags: `newcomer`, `student`, `senior`, `quebec_resident` | Overlays on any style | Eligibility + special packages | Unlocks newcomer/student products; filters out products not offered in their province |

**Assumption:** all three styles and the four flags are in the MVP; newcomer/student are flags because they change eligibility, not preference.

## 3. Architecture

```mermaid
flowchart LR
  UI[Chat UI<br/>Streamlit for MVP] <--> API[Agent service<br/>Python]
  API <--> LLM[(LLM provider<br/>tool calling)]
  API --> TOOLS[Tools]
  TOOLS --> ENG[Scoring engine<br/>deterministic Python]
  TOOLS --> DB[(SQLite → Postgres<br/>institutions, products, offers)]
  API --> LOG[(sessions, profiles,<br/>recommendations, audit)]
  ADMIN[Offer admin<br/>CSV/JSON + review] --> DB
```

**Core principle: the LLM talks, the engine decides.** The LLM never states a rate, fee or bonus from memory.
Every number in a reply must come from a tool result carrying an `offer_id`, `as_of` date and `source_url`.
This is the main defence against hallucinated rates and stale offers.

| Layer | MVP choice | Why |
|---|---|---|
| UI | Streamlit `st.chat_message` (or Gradio) | Fastest path for a Python/data person; swap to Next.js later |
| Agent | Plain Python loop with tool calling (no framework needed) | Fewer moving parts; LangGraph later if the flow grows |
| LLM | Provider-agnostic; tool specs are JSON Schema (works with Anthropic and OpenAI style APIs) | Avoid lock-in |
| Data | SQLite file (`db/finfinder.db`) built from `db/schema.sql` + `data/seed_offers.json` | Zero setup on Windows; same SQL ports to Postgres |
| Engine | `src/finfinder/scoring.py`, stdlib only | Testable, explainable, reproducible |

## 4. Data model

Full definitions: `schemas/*.schema.json` (API contracts) and `db/schema.sql` (storage).

```mermaid
erDiagram
  INSTITUTION ||--o{ PRODUCT : offers
  PRODUCT ||--o{ RATE_TIER : has
  PRODUCT ||--o{ OFFER : has
  OFFER ||--o{ OFFER_CONDITION : requires
  SESSION ||--|| CLIENT_PROFILE : builds
  SESSION ||--o{ MESSAGE : contains
  SESSION ||--o{ RECOMMENDATION : produces
  RECOMMENDATION ||--o{ RECOMMENDATION_ITEM : contains
  RECOMMENDATION_ITEM }o--|| PRODUCT : places
  RECOMMENDATION_ITEM }o--o| OFFER : uses
```

Key ideas:

- **Institution** carries type (`big6`, `online_bank`, `credit_union`, `fintech`, `brokerage`) and deposit protection (`CDIC`, provincial credit-union insurer, `CIPF` for brokerages). Protection is shown in every recommendation.
- **Product** is the durable thing (fees, transactions, ongoing rate tiers, registered types supported, provinces).
- **Offer** is the time-boxed thing (promo rate, cash bonus, fee waiver, cashback %, gift) with `starts_on`, `ends_on`, `new_clients_only`, `as_of`, `source_url`, `verification_status`.
- **Offer conditions** are structured (`direct_deposit`, `min_deposit`, `min_balance`, `hold_days`, `linked_product`, `transactions`, `new_client_window`) so the engine can test feasibility against the profile instead of trusting text.
- **Client profile** is slot-filled by the LLM from conversation. Required slots before recommending: `province`, `banking_style`, `chequing_balance`, `savings_balance`, `has_direct_deposit`, `existing_institutions`. Everything else has defaults.
- **No sensitive identifiers.** Never collect SIN, account numbers, card numbers, login details or exact addresses. Bands are fine for income/assets.

## 5. Agent flow

```mermaid
stateDiagram-v2
  [*] --> Greet
  Greet --> Profile: consent to proceed
  Profile --> Profile: ask next missing slot<br/>(update_profile)
  Profile --> Confirm: required slots filled
  Confirm --> Profile: client corrects something
  Confirm --> Search: client confirms
  Search --> Score: search_products (eligibility filter)
  Score --> Bundle: score_products
  Bundle --> Explain: build_bundles (per style)
  Explain --> WhatIf: "what if I…"
  WhatIf --> Score
  Explain --> [*]: save recommendation
```

| Stage | LLM does | Tools called | Guardrail |
|---|---|---|---|
| Greet | Explain what FinFinder is/isn't; get consent | — | Disclaimer shown once: information, not financial advice |
| Profile | Ask 1–2 questions at a time, conversational; infer style from answers ("I don't mind moving money" → `rate_chaser`) | `update_profile`, `get_missing_fields` | Refuse to store SIN / account numbers; cap at ~8 questions |
| Confirm | Summarise the profile in plain words | `get_profile` | Client must confirm before scoring |
| Search | — | `search_products` | Engine drops ineligible: province, age, existing client for new-client offers, expired offers |
| Score | — | `score_products` | Engine computes 12-month value; LLM never edits numbers |
| Bundle | Pick and phrase | `build_bundles` | Bundles obey style: one institution for `all_in_one`, `max_institutions` for others |
| Explain | Write the answer: one bundle recommended + one alternative; per item: why, value, conditions, end date, protection, source | `get_offer_details` | Every figure cites `offer_id`; stale offers (`as_of` > 14 days) flagged |
| What-if | Change a slot, rescore | `update_profile` → `score_products` | Same as above |

The system prompt and tool specs live in `src/finfinder/agent/prompts.py` and `src/finfinder/agent/tools.py`.

## 6. Scoring engine

For each eligible product (with its best feasible offer) over a 12-month horizon:

```
value_12m = interest_promo + interest_regular + bonus_cash_feasible
          + cashback_value - monthly_fees_not_waived - membership_fees
          - effort_penalty(style, n_conditions, n_institutions)
```

- **Interest**: balance assigned to the product × promo rate × promo days/365 + regular rate × remaining days/365. Tiered rates applied by tier. Caps (`max_promo_balance`) respected.
- **Bonus feasibility**: each condition is checked against the profile. `direct_deposit` needs `has_direct_deposit`; `min_balance` vs assigned balance; `new_client` vs `existing_institutions`. Infeasible → bonus counted as 0 and the condition listed as the blocker ("you'd get $350 if you can move your pay").
- **Fees**: waived when the waiver rule is met by the assigned balance.
- **Effort penalty** (dollar-equivalent, set per style): `rate_chaser` $5/condition, `free_banking` $25/condition, `all_in_one` $40/condition + $150 per extra institution. Tunable in `scoring.py`.
- **Taxes**: MVP ignores tax on interest except a note when the savings is non-registered and the client has TFSA room.
- **Bundles**: the engine assigns roles (`chequing`, `emergency_savings`, `investing`) and searches combinations up to `max_institutions`; `all_in_one` restricts to one institution group.

Output is explainable: every score carries a breakdown dictionary the LLM can quote.

## 7. Offer data operations

- Seed: `data/seed_offers.json`, collected 2026-12-05 from comparison sites (Finder, NerdWallet, Ratehub, Milesopedia, money.ca). Every entry is `verification_status: "aggregator_unverified"`: **check each against the bank's own page before showing it to real clients.** Several sources already conflict (noted per entry in `notes`).
- Refresh cadence: weekly for promos, monthly for products; `ends_on` passing auto-expires an offer.
- Phase 2: a refresh agent that fetches each `source_url`, diffs terms, and queues changes for human approval (never auto-publish).

## 8. Compliance and trust (Canada)

Not legal advice; points to check before launch.

- **Positioning**: "comparison and education," not personalised investment advice. Recommending *which platform to open an account at* is different from recommending *securities*. Do not recommend specific investments; registering as an adviser/dealer is a provincial securities-regulator matter (CSA members) if that ever changes.
- **Privacy**: PIPEDA (and Quebec Law 25 for Quebec residents): purpose statement, consent, data minimisation, retention limit, delete-on-request.
- **Disclosure**: if you take affiliate/referral revenue, disclose it in the UI and keep ranking independent of payouts (log it).
- **Accuracy**: show `as_of` date and source link with each offer; "rates and offers change; confirm with the institution."
- **Deposit protection**: show CDIC / provincial / CIPF; note the CDIC $100k-per-category limit when a suggested balance exceeds it.

## 9. MVP roadmap

| Week | Deliverable |
|---|---|
| 1 | Verify seed offers; finish schema; engine unit tests on 6 sample profiles |
| 2 | Agent loop with tool calling; Streamlit chat; profile slot-filling |
| 3 | Bundling + explanation; what-if; recommendation saved and exportable |
| 4 | 10–15 user tests per style; tune weights and questions; offer refresh routine |

## 10. Open decisions

1. LLM provider and model (tool specs are already provider-neutral).
2. Monetisation (affiliate vs subscription) — affects disclosure design.
3. Whether to include credit cards in v1.1 (strong demand, more data work).
4. French language support (needed for Quebec).
