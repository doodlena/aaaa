"""Pure tests for app/ingestion/corrections.py (no database)."""
from app.ingestion.corrections import add_entry, apply_to_normalized, reapply, record_entry

FOOD = {"pantry"}


def _rec():
    return {"phone": "(555) 000-0000", "schedules": [],
            "services": [{"service_type": "pantry_pickup", "food_types": [], "schedules": [
                {"kind": "distribution", "weekday": 1, "opens": "11:00", "closes": "13:00", "week_of_month": None}]}]}


def test_replay_restores_phone_and_hours_after_source_change():
    f1 = {"field": "phone", "new_value": "(555) 111-2222", "evidence_url": "u", "evidence_quote": "q"}
    f2 = {"field": "hours", "new_hours": [{"kind": "distribution", "weekday": 3, "opens": "11:00", "closes": "13:00",
                                           "week_of_month": 3}], "evidence_url": "u", "evidence_quote": "q"}
    n = _rec()
    for f in (f1, f2):
        n = apply_to_normalized(n, f, True, FOOD)
        add_entry(n, record_entry(f, "d"))
    fresh = _rec()  # what the source sends next time
    fresh["phone"] = "(555) 999-9999"
    out = reapply(fresh, n, True, FOOD)
    assert out["phone"] == "(555) 111-2222"
    assert out["services"][0]["schedules"][0]["weekday"] == 3
    assert len(out["audit_corrections"]) == 2


def test_latest_correction_for_a_field_wins_and_old_logs_are_history_only():
    n = {"audit_corrections": [{"field": "phone", "evidence_url": "old"}]}  # an older log without replay values
    add_entry(n, record_entry({"field": "phone", "new_value": "1"}, "a"))
    add_entry(n, record_entry({"field": "phone", "new_value": "2"}, "b"))
    replayable = [e for e in n["audit_corrections"] if e.get("replay")]
    assert [e["replay"]["new_value"] for e in replayable] == ["2"]
    assert reapply({"phone": "x"}, n, True, FOOD)["phone"] == "2"


def test_reapply_without_corrections_is_a_no_op():
    assert reapply({"phone": "x"}, {"phone": "y"}, True, FOOD) == {"phone": "x"}
