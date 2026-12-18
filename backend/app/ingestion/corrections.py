"""Audit corrections that survive re-imports.

`lantern apply-audit` edits a source record's normalized data (a phone, hours, an address...). The daily refresh
replaces that data whenever the source itself changes, which used to silently undo the correction. Each applied
finding is therefore stored on the record (`normalized["audit_corrections"]`, with its values) and re-applied by
`reapply()` after every re-import, so a correction stays until someone removes it.
"""
import copy

from app.vocab import SERVICE_TYPES

# Fields whose correction is replayed on re-import. `closed_or_not_a_service` is kept by the record's rejected status.
REPLAYABLE = {"categories", "hours", "address", "name", "phone", "eligibility"}


def apply_to_normalized(n: dict, f: dict, first: bool, food_groups: set[str]) -> dict:
    """Return a copy of normalized record data `n` with finding `f` applied. `first`: the listing's first linked record
    (corrected hours and eligibility live there only; the others stop contributing them)."""
    n = copy.deepcopy(n)
    field = f["field"]
    if field == "categories":
        drop = set(f.get("remove_types") or [])
        n["services"] = [sv for sv in n.get("services", []) if sv["service_type"] not in drop]
        if first:
            have = {sv["service_type"] for sv in n["services"]}
            n["services"] += [{"service_type": t, "food_types": [], "schedules": []}
                              for t in (f.get("add_types") or []) if t in SERVICE_TYPES and t not in have]
        if not n["services"]:
            n["services"] = [{"service_type": "other", "food_types": [], "schedules": []}]
    elif field == "hours":
        new = [{"kind": h["kind"], "weekday": h["weekday"], "opens": h["opens"], "closes": h["closes"],
                "week_of_month": h.get("week_of_month"), "appointment_only": False, "notes": None}
               for h in f.get("new_hours") or []]
        for sv in n.get("services", []):
            sv["schedules"] = []
        n["schedules"] = []
        if first:
            dist = [h for h in new if h["kind"] == "distribution"]
            food = [sv for sv in n.get("services", []) if SERVICE_TYPES.get(sv["service_type"]) in food_groups]
            if dist and food:
                food[0]["schedules"] = dist
            n["schedules"] = [h for h in new if h["kind"] == "operating_hours"] + ([] if food else
                             [{**h, "kind": "operating_hours"} for h in dist])
    elif field == "address":
        na = f.get("new_address") or {}
        for k in ("address1", "address2", "city", "zip"):
            if k in na:
                n[k] = na[k] or None
    elif field == "name" and f.get("new_value"):
        n["location_name"] = f["new_value"]
    elif field == "phone" and f.get("new_value"):
        n["phone"] = f["new_value"]
    elif field == "eligibility" and f.get("eligibility_set"):
        from app.vocab import ELIGIBILITY_TYPES

        have = {e["requirement_type"]: e for e in n.get("eligibility", [])}
        for e in f["eligibility_set"]:
            if e["requirement_type"] not in ELIGIBILITY_TYPES:
                continue
            if e["status"] == "unknown":
                have.pop(e["requirement_type"], None)
            else:
                have[e["requirement_type"]] = {"requirement_type": e["requirement_type"], "status": e["status"],
                                               "details": e.get("details"), "values": {}}
        n["eligibility"] = list(have.values()) if first else []
        for sv in n.get("services", []):
            sv["eligibility"] = []
    elif field == "eligibility" and f.get("new_value"):
        from app.ingestion.normalization.text import eligibility_from_text

        n["raw_eligibility_text"] = f["new_value"]
        n["eligibility"] = [{"requirement_type": k, "status": v, "details": f["new_value"], "values": {}}
                            for k, v in eligibility_from_text(f["new_value"]).items()]
        for sv in n.get("services", []):
            sv["eligibility"] = []
    return n


def record_entry(f: dict, date: str) -> dict:
    """The log entry stored on the record: evidence plus the values needed to replay the correction."""
    keep = ("new_value", "new_hours", "new_address", "eligibility_set", "add_types", "remove_types")
    return {"field": f["field"], "evidence_url": f.get("evidence_url"), "evidence_quote": f.get("evidence_quote"),
            "reason": f.get("reason"), "date": date, "replay": {k: f[k] for k in keep if f.get(k) is not None}}


def add_entry(n: dict, entry: dict) -> None:
    """Append `entry` to the record's corrections, replacing an earlier one for the same field (latest wins)."""
    n["audit_corrections"] = [e for e in (n.get("audit_corrections") or []) if e.get("field") != entry["field"]
                              or not e.get("replay")] + [entry]


def reapply(n: dict, previous: dict | None, first: bool, food_groups: set[str]) -> dict:
    """After a re-import replaced a record's data with `n`, carry over and re-apply the corrections that were stored in
    `previous` (the data it replaced). Entries without replay values (older logs) are carried over as history only."""
    entries = (previous or {}).get("audit_corrections") or []
    if not entries:
        return n
    for e in entries:
        if e.get("replay") is not None and e.get("field") in REPLAYABLE:
            n = apply_to_normalized(n, {"field": e["field"], **e["replay"]}, first, food_groups)
    n["audit_corrections"] = entries
    return n
