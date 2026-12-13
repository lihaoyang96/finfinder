"""Tool specs (JSON Schema, provider-neutral) and the dispatcher that runs them against session state."""
from __future__ import annotations

import json
from datetime import date

from .. import profile as prof
from .. import scoring

TOOL_SPECS = [
    {
        "name": "update_profile",
        "description": "Merge facts the client just shared into their profile. Only include fields you learned. "
                       "Never include SIN, account/card numbers or credentials.",
        "input_schema": {
            "type": "object",
            "properties": {"updates": {"type": "object", "description": "Partial ClientProfile (see schemas/client_profile.schema.json)."}},
            "required": ["updates"],
        },
    },
    {
        "name": "get_missing_fields",
        "description": "List required profile fields still missing.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_profile",
        "description": "Return the current profile so you can summarise it for confirmation.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "confirm_profile",
        "description": "Mark the profile as confirmed by the client. Required before build_bundles.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "search_products",
        "description": "Eligible products/offers for one role, with reasons others were excluded.",
        "input_schema": {
            "type": "object",
            "properties": {"role": {"type": "string", "enum": ["chequing", "emergency_savings", "investing"]}},
            "required": ["role"],
        },
    },
    {
        "name": "build_bundles",
        "description": "Score eligible products and return up to 3 bundles (primary first) with 12-month value breakdowns, "
                       "conditions, warnings, sources. Use these numbers verbatim.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_offer_details",
        "description": "Full stored record for one offer_id (terms, dates, source, verification status).",
        "input_schema": {"type": "object", "properties": {"offer_id": {"type": "string"}}, "required": ["offer_id"]},
    },
]


class Session:
    def __init__(self, catalog: dict, today: date | None = None):
        self.catalog = catalog
        self.today = today or date.today()
        self.profile = prof.new_profile()
        for k in prof.REQUIRED:
            self.profile.setdefault(k, None)
        self.confirmed = False
        self.last_recommendation = None


def run_tool(session: Session, name: str, args: dict) -> str:
    """Execute a tool and return a JSON string for the LLM."""
    try:
        if name == "update_profile":
            session.profile, errors = prof.apply_update(session.profile, args.get("updates", {}))
            session.confirmed = False
            out = {"ok": not errors, "errors": errors, "missing": prof.missing_fields(session.profile)}
        elif name == "get_missing_fields":
            out = {"missing": prof.missing_fields(session.profile)}
        elif name == "get_profile":
            out = prof.public_view(session.profile)
        elif name == "confirm_profile":
            missing = prof.missing_fields(session.profile)
            session.confirmed = not missing
            out = {"confirmed": session.confirmed, "missing": missing}
        elif name == "search_products":
            if prof.missing_fields(session.profile):
                out = {"error": "Profile incomplete", "missing": prof.missing_fields(session.profile)}
            else:
                res = scoring.search_products(session.catalog, session.profile, args["role"], session.today)
                out = {"eligible": sorted({p["product_id"] for p, _ in res["candidates"]}), "excluded": res["excluded"]}
        elif name == "build_bundles":
            if not session.confirmed:
                out = {"error": "Ask the client to confirm their profile first (then call confirm_profile)."}
            else:
                out = scoring.build_bundles(session.catalog, session.profile, session.today)
                session.last_recommendation = out
        elif name == "get_offer_details":
            hit = session.catalog["offers"].get(args["offer_id"])
            out = {"error": "Unknown offer_id"} if not hit else {**hit[0], "product_id": hit[1]}
        else:
            out = {"error": f"Unknown tool {name}"}
    except Exception as e:  # surface errors to the model instead of crashing the chat
        out = {"error": f"{type(e).__name__}: {e}"}
    return json.dumps(out, default=str)
