"""Create db/finfinder.db from db/schema.sql and load data/seed_offers.json.

Usage:  python scripts/init_db.py          (rebuilds the database from scratch)
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "finfinder.db"


def main():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data" / "seed_offers.json").read_text(encoding="utf-8"))

    for i in data["institutions"]:
        con.execute("INSERT INTO institution VALUES (?,?,?,?,?,?,?)",
                    (i["institution_id"], i["name"], i.get("group"), i["type"], i["protection"],
                     int(i.get("has_branches", False)), json.dumps(i.get("provinces", []))))
    n_offers = 0
    for p in data["products"]:
        con.execute(
            """INSERT INTO product (product_id, institution_id, name, category, registered_types_json, monthly_fee,
               fee_waiver_min_balance, conditional_rate, rate_conditions_json, membership_options_json,
               unlimited_transactions, free_etransfers, usd_available, commission_stock_etf, eligibility_json,
               source_url, as_of, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (p["product_id"], p["institution_id"], p["name"], p["category"],
             json.dumps(p.get("registered_types", ["non_registered"])), p.get("monthly_fee", 0),
             p.get("fee_waiver_min_balance"), p.get("conditional_rate"), json.dumps(p.get("rate_conditions", [])),
             json.dumps(p.get("membership_options", [])), int(p.get("unlimited_transactions", True)),
             int(p.get("free_etransfers", True)), int(p.get("usd_available", False)), p.get("commission_stock_etf"),
             json.dumps(p.get("eligibility", {})), p.get("source_url"), p.get("as_of"), p.get("notes")))
        for t in p.get("rate_tiers", []):
            con.execute("INSERT INTO rate_tier VALUES (?,?,?,?)", (p["product_id"], t["min_balance"], t.get("max_balance"), t["rate"]))
        for o in p.get("offers", []):
            n_offers += 1
            con.execute(
                """INSERT INTO offer (offer_id, product_id, kind, summary, promo_rate, promo_days, max_promo_balance,
                   cash_value, cashback_pct, cashback_cap, starts_on, ends_on, new_clients_only, source_url, as_of,
                   verification_status, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (o["offer_id"], p["product_id"], o["kind"], o.get("summary"), o.get("promo_rate"), o.get("promo_days"),
                 o.get("max_promo_balance"), o.get("cash_value"), o.get("cashback_pct"), o.get("cashback_cap"),
                 o.get("starts_on"), o.get("ends_on"), int(o.get("new_clients_only", True)), o["source_url"],
                 o["as_of"], o["verification_status"], o.get("notes")))
            for seq, c in enumerate(o.get("conditions", [])):
                con.execute("INSERT INTO offer_condition VALUES (?,?,?,?,?,?,?,?)",
                            (o["offer_id"], seq, c["kind"], c.get("amount"), c.get("months"), c.get("days"),
                             c.get("product_id"), c.get("text")))
    con.commit()
    print(f"Built {DB}: {len(data['institutions'])} institutions, {len(data['products'])} products, {n_offers} offers.")
    con.close()


if __name__ == "__main__":
    sys.exit(main())
