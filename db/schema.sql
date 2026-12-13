-- FinFinder storage schema (SQLite for MVP; portable to Postgres with minor type changes).
PRAGMA foreign_keys = ON;

-- ---------- Catalog ----------
CREATE TABLE IF NOT EXISTS institution (
    institution_id  TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    grp             TEXT,                          -- parent group for all_in_one bundling
    type            TEXT NOT NULL CHECK (type IN ('big6','online_bank','credit_union','fintech','brokerage','trust_company')),
    protection      TEXT NOT NULL CHECK (protection IN ('CDIC','provincial','CIPF','CDIC_via_partner','none')),
    has_branches    INTEGER NOT NULL DEFAULT 0,
    provinces_json  TEXT NOT NULL DEFAULT '[]'      -- empty = national
);

CREATE TABLE IF NOT EXISTS product (
    product_id              TEXT PRIMARY KEY,
    institution_id          TEXT NOT NULL REFERENCES institution(institution_id),
    name                    TEXT NOT NULL,
    category                TEXT NOT NULL CHECK (category IN ('chequing','savings','hybrid','brokerage','robo','gic')),
    registered_types_json   TEXT NOT NULL DEFAULT '["non_registered"]',
    monthly_fee             REAL NOT NULL DEFAULT 0,
    fee_waiver_min_balance  REAL,
    conditional_rate        REAL,
    rate_conditions_json    TEXT NOT NULL DEFAULT '[]',
    membership_options_json TEXT NOT NULL DEFAULT '[]',
    unlimited_transactions  INTEGER NOT NULL DEFAULT 1,
    free_etransfers         INTEGER NOT NULL DEFAULT 1,
    usd_available           INTEGER NOT NULL DEFAULT 0,
    commission_stock_etf    REAL,
    eligibility_json        TEXT NOT NULL DEFAULT '{}',
    source_url              TEXT,
    as_of                   TEXT,
    notes                   TEXT,
    is_active               INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS rate_tier (
    product_id   TEXT NOT NULL REFERENCES product(product_id) ON DELETE CASCADE,
    min_balance  REAL NOT NULL,
    max_balance  REAL,
    rate         REAL NOT NULL,
    PRIMARY KEY (product_id, min_balance)
);

CREATE TABLE IF NOT EXISTS offer (
    offer_id             TEXT PRIMARY KEY,
    product_id           TEXT NOT NULL REFERENCES product(product_id) ON DELETE CASCADE,
    kind                 TEXT NOT NULL CHECK (kind IN ('promo_rate','cash_bonus','fee_waiver','cashback_pct','gift','transfer_fee_rebate')),
    summary              TEXT,
    promo_rate           REAL,
    promo_days           INTEGER,
    max_promo_balance    REAL,
    cash_value           REAL,
    cashback_pct         REAL,
    cashback_cap         REAL,
    starts_on            TEXT,
    ends_on              TEXT,
    new_clients_only     INTEGER NOT NULL DEFAULT 1,
    source_url           TEXT NOT NULL,
    as_of                TEXT NOT NULL,
    verification_status  TEXT NOT NULL CHECK (verification_status IN ('verified_bank_site','aggregator_unverified','conflicting_sources','expired')),
    notes                TEXT
);

CREATE TABLE IF NOT EXISTS offer_condition (
    offer_id    TEXT NOT NULL REFERENCES offer(offer_id) ON DELETE CASCADE,
    seq         INTEGER NOT NULL,
    kind        TEXT NOT NULL,
    amount      REAL,
    months      INTEGER,
    days        INTEGER,
    product_id  TEXT,
    text        TEXT,
    PRIMARY KEY (offer_id, seq)
);

CREATE INDEX IF NOT EXISTS idx_offer_product ON offer(product_id);
CREATE INDEX IF NOT EXISTS idx_offer_ends ON offer(ends_on);

-- ---------- Conversations ----------
CREATE TABLE IF NOT EXISTS session (
    session_id   TEXT PRIMARY KEY,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    consented_at TEXT,
    status       TEXT NOT NULL DEFAULT 'profiling' CHECK (status IN ('profiling','confirmed','recommended','closed'))
);

CREATE TABLE IF NOT EXISTS client_profile (
    session_id    TEXT PRIMARY KEY REFERENCES session(session_id) ON DELETE CASCADE,
    profile_json  TEXT NOT NULL,                  -- validated against schemas/client_profile.schema.json
    confirmed     INTEGER NOT NULL DEFAULT 0,
    updated_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS message (
    message_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   TEXT NOT NULL REFERENCES session(session_id) ON DELETE CASCADE,
    role         TEXT NOT NULL CHECK (role IN ('user','assistant','tool')),
    content      TEXT NOT NULL,
    tool_name    TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recommendation (
    recommendation_id  TEXT PRIMARY KEY,
    session_id         TEXT NOT NULL REFERENCES session(session_id) ON DELETE CASCADE,
    created_at         TEXT NOT NULL DEFAULT (datetime('now')),
    engine_version     TEXT NOT NULL,
    catalog_as_of      TEXT NOT NULL,
    payload_json       TEXT NOT NULL              -- validated against schemas/recommendation.schema.json
);

CREATE TABLE IF NOT EXISTS recommendation_item (
    recommendation_id  TEXT NOT NULL REFERENCES recommendation(recommendation_id) ON DELETE CASCADE,
    bundle_id          TEXT NOT NULL,
    role               TEXT NOT NULL,
    product_id         TEXT NOT NULL REFERENCES product(product_id),
    offer_id           TEXT REFERENCES offer(offer_id),
    assigned_balance   REAL,
    value_12m          REAL,
    PRIMARY KEY (recommendation_id, bundle_id, role)
);

-- Offers that are live on a given date (pass date as :today, ISO yyyy-mm-dd).
CREATE VIEW IF NOT EXISTS v_live_offer AS
SELECT o.*, p.institution_id, p.category
FROM offer o JOIN product p USING (product_id)
WHERE p.is_active = 1 AND o.verification_status <> 'expired';
