"""Load the offer catalog (JSON seed or SQLite) into plain dicts the engine uses."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED_PATH = ROOT / "data" / "seed_offers.json"
DB_PATH = ROOT / "db" / "finfinder.db"


def load_from_json(path: Path = SEED_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return _index(data["institutions"], data["products"], data["as_of"])


def load_from_db(path: Path = DB_PATH) -> dict:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    insts = []
    for r in con.execute("SELECT * FROM institution"):
        insts.append({
            "institution_id": r["institution_id"], "name": r["name"], "group": r["grp"],
            "type": r["type"], "protection": r["protection"],
            "has_branches": bool(r["has_branches"]), "provinces": json.loads(r["provinces_json"]),
        })
    products = []
    for r in con.execute("SELECT * FROM product WHERE is_active = 1"):
        p = {
            "product_id": r["product_id"], "institution_id": r["institution_id"], "name": r["name"],
            "category": r["category"], "registered_types": json.loads(r["registered_types_json"]),
            "monthly_fee": r["monthly_fee"], "fee_waiver_min_balance": r["fee_waiver_min_balance"],
            "conditional_rate": r["conditional_rate"], "rate_conditions": json.loads(r["rate_conditions_json"]),
            "membership_options": json.loads(r["membership_options_json"]),
            "unlimited_transactions": bool(r["unlimited_transactions"]), "free_etransfers": bool(r["free_etransfers"]),
            "usd_available": bool(r["usd_available"]), "commission_stock_etf": r["commission_stock_etf"],
            "eligibility": json.loads(r["eligibility_json"]), "source_url": r["source_url"],
            "as_of": r["as_of"], "notes": r["notes"],
        }
        p["rate_tiers"] = [dict(t) for t in con.execute(
            "SELECT min_balance, max_balance, rate FROM rate_tier WHERE product_id = ? ORDER BY min_balance",
            (p["product_id"],))]
        p["offers"] = []
        for o in con.execute("SELECT * FROM offer WHERE product_id = ?", (p["product_id"],)):
            od = dict(o)
            od["new_clients_only"] = bool(od["new_clients_only"])
            od["conditions"] = [dict(c) for c in con.execute(
                "SELECT kind, amount, months, days, product_id, text FROM offer_condition WHERE offer_id = ? ORDER BY seq",
                (od["offer_id"],))]
            p["offers"].append(od)
        products.append(p)
    as_of = con.execute("SELECT MAX(as_of) FROM offer").fetchone()[0]
    con.close()
    return _index(insts, products, as_of)


def _index(institutions: list, products: list, as_of: str) -> dict:
    inst = {i["institution_id"]: i for i in institutions}
    prod = {p["product_id"]: p for p in products}
    offers = {o["offer_id"]: (o, p["product_id"]) for p in products for o in p.get("offers", [])}
    return {"as_of": as_of, "institutions": inst, "products": prod, "offers": offers}
