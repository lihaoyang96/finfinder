"""Deterministic scoring + bundling engine.

The LLM never computes money. It calls these functions (via tools) and explains the output.
All values are CAD over a 12-month horizon from `today`.
"""
from __future__ import annotations

import itertools
from datetime import date, timedelta

DAYS = 365
STALE_AFTER_DAYS = 14
ENDS_SOON_DAYS = 14
CDIC_LIMIT = 100_000

# Per-style weights. value_12m is always real dollars; `score` is what ranking uses.
STYLE = {
    "rate_chaser":  {"promo_w": 1.0, "bonus_w": 1.0, "effort_per_condition": 5,  "per_extra_institution": 0,   "fee_tolerant": True},
    "free_banking": {"promo_w": 0.5, "bonus_w": 0.6, "effort_per_condition": 25, "per_extra_institution": 50,  "fee_tolerant": False},
    "all_in_one":   {"promo_w": 0.7, "bonus_w": 0.7, "effort_per_condition": 40, "per_extra_institution": 150, "fee_tolerant": True},
}

ROLE_CATEGORIES = {
    "chequing": {"chequing", "hybrid"},
    "emergency_savings": {"savings", "hybrid"},
    "investing": {"brokerage", "robo"},
}


def _d(s):
    return date.fromisoformat(s) if s else None


# ---------------------------------------------------------------- eligibility
def product_eligible(product: dict, inst: dict, profile: dict) -> tuple[bool, str]:
    prov = profile.get("province")
    if inst.get("provinces") and prov not in inst["provinces"]:
        return False, f"{inst['name']} does not serve {prov}"
    el = product.get("eligibility") or {}
    if prov in (el.get("excluded_provinces") or []):
        return False, f"Not offered in {prov}"
    if el.get("newcomers_only") and profile.get("residency_status") not in ("newcomer_under_5y", "international_student", "temporary_worker"):
        return False, "Newcomers only"
    if el.get("students_only") and not profile.get("is_student"):
        return False, "Students only"
    return True, ""


def offer_status(offer: dict, product: dict, profile: dict, today: date) -> tuple[bool, str]:
    if offer.get("verification_status") == "expired":
        return False, "Offer expired"
    if offer.get("ends_on") and _d(offer["ends_on"]) < today:
        return False, f"Offer ended {offer['ends_on']}"
    if offer.get("starts_on") and _d(offer["starts_on"]) > today:
        return False, f"Offer starts {offer['starts_on']}"
    if offer.get("new_clients_only") and product["institution_id"] in (profile.get("existing_institutions") or []):
        return False, "New clients only (you already bank there)"
    return True, ""


# ---------------------------------------------------------------- money maths
def _regular_rate(product: dict, balance: float, profile: dict, style: str) -> tuple[float, float, str | None]:
    """Returns (rate %, annual membership fee, membership name)."""
    rate = 0.0
    for t in sorted(product.get("rate_tiers") or [], key=lambda t: t["min_balance"]):
        if balance >= t["min_balance"] and (t.get("max_balance") is None or balance <= t["max_balance"]):
            rate = t["rate"]
    if product.get("conditional_rate") is not None:
        conds = product.get("rate_conditions") or []
        if all(_condition_feasible(c, balance, profile, set())[0] for c in conds):
            rate = max(rate, product["conditional_rate"])
    best = (rate, 0.0, None)
    for m in product.get("membership_options") or []:
        fee = 12 * m["monthly_fee"]
        if fee > 0 and not STYLE[style]["fee_tolerant"]:
            continue
        if balance * m["rate"] / 100 - fee > balance * best[0] / 100 - best[1]:
            best = (m["rate"], fee, m["name"])
    return best


def _condition_feasible(c: dict, balance: float, profile: dict, bundle_products: set) -> tuple[bool, str]:
    k = c["kind"]
    if k == "direct_deposit":
        if not profile.get("has_direct_deposit"):
            return False, "needs a recurring direct deposit (e.g. your pay)"
        need = c.get("amount") or 0
        have = profile.get("monthly_direct_deposit") or 0
        if have and have < need:
            return False, f"needs ${need:,.0f}/month direct deposit"
        return True, ""
    if k in ("min_deposit", "min_balance"):
        need = c.get("amount") or 0
        return (balance >= need, f"needs at least ${need:,.0f} deposited")
    if k == "linked_product":
        return (c.get("product_id") in bundle_products, f"needs {c.get('product_id')} in the same setup")
    return True, ""  # new_client handled by offer_status; other/hold/online are effort only


def score_item(product: dict, offer: dict | None, role: str, balance: float, profile: dict,
               catalog: dict, today: date, bundle_products: set | None = None) -> dict:
    style = profile["banking_style"]
    w = STYLE[style]
    bundle_products = bundle_products if bundle_products is not None else {product["product_id"]}
    inst = catalog["institutions"][product["institution_id"]]

    reg_rate, membership_fee, membership = _regular_rate(product, balance, profile, style)
    bd = {"interest_promo": 0.0, "interest_regular": 0.0, "bonus": 0.0, "cashback": 0.0,
          "fees": 0.0, "effort_penalty": 0.0}
    conditions, blocked, warnings = [], [], []
    feasible = True

    # Fees
    waived = product.get("fee_waiver_min_balance") is not None and balance >= product["fee_waiver_min_balance"]
    bd["fees"] = -(0.0 if waived else 12 * product.get("monthly_fee", 0)) - membership_fee
    if product.get("monthly_fee") and not waived:
        warnings.append(f"${product['monthly_fee']:.2f}/month fee"
                        + (f" unless you keep ${product['fee_waiver_min_balance']:,.0f}" if product.get("fee_waiver_min_balance") else ""))

    promo_days = 0
    if offer:
        for c in offer.get("conditions") or []:
            ok, why = _condition_feasible(c, balance, profile, bundle_products)
            if c["kind"] != "new_client":
                conditions.append(c.get("text") or c["kind"])
            if not ok:
                feasible = False
                blocked.append(f"{offer['summary']} — {why}")
        if feasible:
            kind = offer["kind"]
            if kind == "promo_rate" and offer.get("promo_rate"):
                promo_days = min(offer.get("promo_days") or 0, DAYS)
                cap = offer.get("max_promo_balance") or balance
                b_p = min(balance, cap)
                bd["interest_promo"] = b_p * offer["promo_rate"] / 100 * promo_days / DAYS
            elif kind in ("cash_bonus", "fee_waiver", "gift"):
                bd["bonus"] = offer.get("cash_value") or 0
            elif kind == "cashback_pct":
                cb = balance * (offer.get("cashback_pct") or 0) / 100
                if offer.get("cashback_cap"):
                    cb = min(cb, offer["cashback_cap"])
                bd["cashback"] = cb + (offer.get("cash_value") or 0)
            # transfer_fee_rebate offsets a cost; not counted as value.
            if offer.get("verification_status") != "verified_bank_site":
                warnings.append(f"Offer not yet verified on {inst['name']}'s site ({offer['verification_status']})")
            if offer.get("ends_on") and _d(offer["ends_on"]) - today <= timedelta(days=ENDS_SOON_DAYS):
                warnings.append(f"Offer ends soon: {offer['ends_on']}")
            if offer.get("as_of") and (today - _d(offer["as_of"])).days > STALE_AFTER_DAYS:
                warnings.append(f"Offer data is stale (as of {offer['as_of']})")

    # Regular interest on what the promo doesn't cover
    if bd["interest_promo"]:
        cap = offer.get("max_promo_balance") or balance
        b_p = min(balance, cap)
        bd["interest_regular"] = (b_p * reg_rate / 100 * (DAYS - promo_days) / DAYS
                                  + (balance - b_p) * reg_rate / 100)
    else:
        bd["interest_regular"] = balance * reg_rate / 100

    bd["effort_penalty"] = -w["effort_per_condition"] * len(conditions)
    value_12m = sum(v for k, v in bd.items() if k != "effort_penalty")
    score = (bd["interest_regular"] + w["promo_w"] * bd["interest_promo"]
             + w["bonus_w"] * (bd["bonus"] + bd["cashback"]) + bd["fees"] + bd["effort_penalty"])

    if role == "chequing" and not product.get("free_etransfers", True) and (profile.get("needs") or {}).get("monthly_etransfers", 0) > 0:
        warnings.append("Interac e-Transfers may cost extra on this account")
    if balance > CDIC_LIMIT and inst["protection"] in ("CDIC", "CDIC_via_partner"):
        warnings.append("Balance above CDIC's $100,000 per-category limit at one member")
    if inst["protection"] == "CDIC_via_partner":
        warnings.append("Deposits protected through a partner CDIC member: check the structure")

    return {
        "role": role,
        "product_id": product["product_id"],
        "product_name": product["name"],
        "institution_id": product["institution_id"],
        "institution_name": inst["name"],
        "offer_id": offer["offer_id"] if (offer and feasible) else None,
        "offer_summary": offer["summary"] if (offer and feasible) else None,
        "membership": membership,
        "assigned_balance": round(balance, 2),
        "regular_rate": reg_rate,
        "value_12m": round(value_12m, 2),
        "score": round(score, 2),
        "breakdown": {k: round(v, 2) for k, v in bd.items()},
        "conditions_to_meet": conditions if feasible else [],
        "blocked_bonuses": blocked,
        "offer_ends_on": offer.get("ends_on") if (offer and feasible) else None,
        "next_action_date": (today + timedelta(days=promo_days)).isoformat() if promo_days else None,
        "protection": inst["protection"],
        "source_url": (offer or {}).get("source_url") or product.get("source_url"),
        "as_of": (offer or {}).get("as_of") or product.get("as_of"),
        "warnings": warnings,
        "_requires": [c["product_id"] for c in (offer or {}).get("conditions", []) if c["kind"] == "linked_product"],
        "_group": inst.get("group") or inst["institution_id"],
    }


# ---------------------------------------------------------------- search + rank
def role_balance(profile: dict, role: str) -> float:
    return {"chequing": profile.get("chequing_balance") or 0,
            "emergency_savings": profile.get("savings_balance") or 0,
            "investing": profile.get("investable_assets") or 0}[role]


def roles_for(profile: dict) -> list[str]:
    roles = ["chequing", "emergency_savings"]
    if (profile.get("investable_assets") or 0) > 0 or profile.get("investing_style") in ("diy", "robo"):
        roles.append("investing")
    return roles


def search_products(catalog: dict, profile: dict, role: str, today: date) -> dict:
    """Eligible (product, offer|None) candidates for a role, plus reasons for exclusions."""
    cands, excluded = [], []
    needs = profile.get("needs") or {}
    for p in catalog["products"].values():
        if p["category"] not in ROLE_CATEGORIES[role]:
            continue
        inst = catalog["institutions"][p["institution_id"]]
        ok, why = product_eligible(p, inst, profile)
        if ok and role == "chequing" and (needs.get("branch_access") or needs.get("cash_deposits")) and not inst["has_branches"]:
            ok, why = False, "No branches (you need branch access / cash deposits)"
        if ok and profile["banking_style"] == "free_banking" and p.get("monthly_fee", 0) > 0:
            wb = p.get("fee_waiver_min_balance")
            if wb is None or role_balance(profile, role) < wb:
                ok, why = False, "Has a monthly fee you wouldn't have waived"
        if not ok:
            excluded.append({"product_id": p["product_id"], "reason": why})
            continue
        cands.append((p, None))
        for o in p.get("offers") or []:
            live, why = offer_status(o, p, profile, today)
            if live:
                cands.append((p, o))
            else:
                excluded.append({"product_id": p["product_id"], "offer_id": o["offer_id"], "reason": why})
    return {"candidates": cands, "excluded": excluded}


def score_products(catalog: dict, profile: dict, role: str, today: date, top_n: int = 6) -> list[dict]:
    bal = role_balance(profile, role)
    found = search_products(catalog, profile, role, today)
    items = [score_item(p, o, role, bal, profile, catalog, today,
                        bundle_products={p["product_id"]} | {c.get("product_id") for c in (o or {}).get("conditions", []) if c.get("product_id")})
             for p, o in found["candidates"]]
    # Infeasible offer variants: surface them on every variant of that product as "you could unlock…"
    blocked_by_product: dict[str, list] = {}
    for it in items:
        blocked_by_product.setdefault(it["product_id"], []).extend(it["blocked_bonuses"])
    items = [it for it in items if not (it["blocked_bonuses"] and it["offer_id"] is None
                                        and any(o["product_id"] == it["product_id"] and not o["blocked_bonuses"] for o in items))]
    for it in items:
        it["blocked_bonuses"] = sorted(set(blocked_by_product[it["product_id"]]))
    items.sort(key=lambda x: x["score"], reverse=True)
    seen, out = set(), []
    for it in items:
        key = (it["product_id"], it["offer_id"])
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out[:top_n]


# ---------------------------------------------------------------- bundling
def build_bundles(catalog: dict, profile: dict, today: date | None = None, max_bundles: int = 3) -> dict:
    today = today or date.today()
    style = profile["banking_style"]
    w = STYLE[style]
    roles = roles_for(profile)
    # Keep every candidate: truncating per role drops same-institution options all_in_one needs.
    per_role = {r: score_products(catalog, profile, r, today, top_n=10_000) for r in roles}
    if any(not per_role[r] for r in roles):
        return {"bundles": [], "note": "No eligible product for: " + ", ".join(r for r in roles if not per_role[r])}

    max_inst = 1 if style == "all_in_one" else (profile.get("max_institutions") or 3)
    if style == "all_in_one" and profile.get("preferred_institution"):
        pref = catalog["institutions"].get(profile["preferred_institution"], {}).get("group")
    else:
        pref = None

    combos = []
    for combo in itertools.product(*[per_role[r] for r in roles]):
        pids = {it["product_id"] for it in combo}
        if any(req not in pids for it in combo for req in it["_requires"]):
            continue
        groups = {it["_group"] for it in combo}
        insts = {it["institution_id"] for it in combo}
        n = len(groups) if style == "all_in_one" else len(insts)
        if n > max_inst:
            continue
        if pref and groups != {pref}:
            continue
        # Same product used for two roles: count fees/bonus once (e.g. EQ as chequing + savings)
        items, seen_prod, seen_offer = [], set(), set()
        for it in combo:
            it = {**it, "breakdown": dict(it["breakdown"])}
            if it["product_id"] in seen_prod:
                it["breakdown"]["fees"] = 0.0
                it["breakdown"]["effort_penalty"] = 0.0
            if it["offer_id"] and it["offer_id"] in seen_offer:
                it["breakdown"]["bonus"] = it["breakdown"]["cashback"] = 0.0
                it["offer_id"] = it["offer_summary"] = None
            seen_prod.add(it["product_id"])
            if it["offer_id"]:
                seen_offer.add(it["offer_id"])
            it["value_12m"] = round(sum(v for k, v in it["breakdown"].items() if k != "effort_penalty"), 2)
            items.append(it)
        value = sum(it["value_12m"] for it in items)
        score = sum(it["score"] for it in items) - w["per_extra_institution"] * (len(insts) - 1)
        combos.append((score, value, len(insts), items))

    if not combos:
        return {"bundles": [], "note": "No combination fits your institution limit."}

    combos.sort(key=lambda c: c[0], reverse=True)
    picks = [("Best fit for your style", combos[0])]
    max_val = max(combos, key=lambda c: c[1])
    if max_val is not combos[0]:
        picks.append(("Highest dollar value (more moving parts)", max_val))
    simplest = min(combos, key=lambda c: (c[2], -c[0]))
    if all(simplest is not p[1] for p in picks):
        picks.append(("Simplest setup", simplest))

    bundles = []
    for i, (label, (score, value, n_inst, items)) in enumerate(picks[:max_bundles]):
        bundles.append({
            "bundle_id": f"b{i + 1}",
            "label": label,
            "style": style,
            "is_primary": i == 0,
            "institutions": sorted({it["institution_name"] for it in items}),
            "total_value_12m": round(value, 2),
            "score": round(score, 2),
            "items": [{k: v for k, v in it.items() if not k.startswith("_")} for it in items],
        })
    return {"catalog_as_of": catalog["as_of"], "today": today.isoformat(), "bundles": bundles}
