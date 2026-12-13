"""Client profile: defaults, required slots, and a light validator (no external deps)."""
from __future__ import annotations

import copy

REQUIRED = ["province", "banking_style", "chequing_balance", "savings_balance",
            "has_direct_deposit", "existing_institutions"]

STYLES = {"rate_chaser", "free_banking", "all_in_one"}
PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}

# Never store these. The agent's update_profile tool rejects any key containing them.
FORBIDDEN_KEY_FRAGMENTS = ("sin", "social_insurance", "account_number", "card_number",
                           "password", "pin", "login", "transit", "routing")

DEFAULTS = {
    "age_band": "25-34",
    "residency_status": "citizen",
    "is_student": False,
    "max_institutions": 3,
    "preferred_institution": None,
    "monthly_direct_deposit": 0,
    "income_band": "undisclosed",
    "monthly_savings_contribution": 0,
    "investable_assets": 0,
    "investing_style": "none",
    "registered_intent": [],
    "needs": {"branch_access": False, "cash_deposits": False, "usd_account": False,
              "paper_cheques": False, "monthly_transactions": 25, "monthly_etransfers": 5},
    "notes": "",
}
# Required slots (incl. existing_institutions) have no default: the agent must ask.


def new_profile() -> dict:
    return copy.deepcopy(DEFAULTS)


def missing_fields(profile: dict) -> list[str]:
    return [k for k in REQUIRED if profile.get(k) is None]


def apply_update(profile: dict, updates: dict) -> tuple[dict, list[str]]:
    """Merge updates into profile. Returns (profile, errors)."""
    errors = []
    for key, val in updates.items():
        low = key.lower()
        if any(frag in low for frag in FORBIDDEN_KEY_FRAGMENTS):
            errors.append(f"Refused to store '{key}': sensitive identifiers are never collected.")
            continue
        if key == "province" and val not in PROVINCES:
            errors.append(f"Unknown province '{val}'.")
            continue
        if key == "banking_style" and val not in STYLES:
            errors.append(f"banking_style must be one of {sorted(STYLES)}.")
            continue
        if key in ("chequing_balance", "savings_balance", "investable_assets",
                   "monthly_direct_deposit", "monthly_savings_contribution"):
            try:
                val = float(val)
                if val < 0:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{key} must be a non-negative number.")
                continue
        if key == "needs" and isinstance(val, dict):
            profile.setdefault("needs", {}).update(val)
            continue
        profile[key] = val
    if profile.get("banking_style") == "all_in_one":
        profile["max_institutions"] = 1
    return profile, errors


def public_view(profile: dict) -> dict:
    return {k: v for k, v in profile.items() if not k.startswith("_")}
