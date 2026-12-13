"""Run the scoring engine on three sample clients (one per banking style). No LLM needed.

Usage:  python scripts/demo_profiles.py            (reads db/finfinder.db; run init_db.py first)
        python scripts/demo_profiles.py --json     (reads data/seed_offers.json directly)
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from finfinder import catalog as cat          # noqa: E402
from finfinder.profile import apply_update, new_profile  # noqa: E402
from finfinder.scoring import build_bundles   # noqa: E402

TODAY = date(2026, 12, 5)  # pin to the seed data date so results are reproducible

SAMPLES = {
    "Maya (rate chaser, ON)": {
        "province": "ON", "banking_style": "rate_chaser", "chequing_balance": 3000, "savings_balance": 25000,
        "has_direct_deposit": True, "monthly_direct_deposit": 4500, "existing_institutions": ["td"],
        "investable_assets": 10000, "investing_style": "diy", "registered_intent": ["TFSA"],
    },
    "Sam (free banking, BC, newcomer)": {
        "province": "BC", "banking_style": "free_banking", "chequing_balance": 1500, "savings_balance": 6000,
        "has_direct_deposit": True, "existing_institutions": [], "residency_status": "newcomer_under_5y",
    },
    "Lin (all-in-one, QC, wants a branch)": {
        "province": "QC", "banking_style": "all_in_one", "chequing_balance": 5000, "savings_balance": 15000,
        "has_direct_deposit": True, "existing_institutions": ["rbc"], "needs": {"branch_access": True},
    },
}


def main():
    catalog = cat.load_from_json() if "--json" in sys.argv else cat.load_from_db()
    for name, facts in SAMPLES.items():
        p, errs = apply_update(new_profile(), facts)
        assert not errs, errs
        res = build_bundles(catalog, p, TODAY)
        print("=" * 78)
        print(name)
        if not res["bundles"]:
            print("  ", res.get("note"))
            continue
        for b in res["bundles"]:
            print(f"\n  [{b['bundle_id']}] {b['label']}  ->  ${b['total_value_12m']:,.0f} / 12 months  "
                  f"({', '.join(b['institutions'])})")
            for it in b["items"]:
                extra = f" + {it['offer_id']}" if it["offer_id"] else ""
                print(f"     {it['role']:<18} {it['product_name']}{extra}")
                print(f"     {'':<18} ${it['assigned_balance']:,.0f} -> ${it['value_12m']:,.0f}  {it['breakdown']}")
                for wmsg in it["warnings"]:
                    print(f"     {'':<18} ! {wmsg}")
                for bl in it["blocked_bonuses"]:
                    print(f"     {'':<18} x blocked: {bl}")
    print("=" * 78)


if __name__ == "__main__":
    main()
