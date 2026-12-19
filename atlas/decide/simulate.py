"""Impact of working the priority lists for one notice window. Every assumption carries its low, central and high value."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Assumption:
    name: str
    cautious: float
    central: float
    optimistic: float
    unit: str
    reason: str


ASSUMPTIONS = {
    a.name: a for a in [
        Assumption("worked_share", 0.3, 0.5, 0.7, "share",
                   "Share of priority items reps actually work in the window"),
        Assumption("hours_per_item", 8, 6, 4, "hours",
                   "Rep time to research, contact and follow up one item (the cautious case assumes more hours)"),
        Assumption("materials_share_shift", -0.10, 0.0, 0.10, "points",
                   "Shift applied to every materials-share assumption, to show how much the result rests on it"),
        Assumption("stale_close_hours", 0.25, 0.25, 0.25, "hours",
                   "Time to close out one stale opportunity in the CRM"),
        Assumption("stale_chase_hours_per_week", 0.2, 0.3, 0.5, "hours/week",
                   "Time a stale opportunity costs a rep each week while it stays open (reminders, reporting)"),
        Assumption("weeks", 13, 13, 13, "weeks", "Length of the notice window the opportunities came from"),
    ]
}


def run(items: list[dict], stale_open_opps: int, selling_hours_per_week: float, case: str) -> dict[str, float]:
    """items: rows with market_potential_gbp, score, materials_share, newly_covered (bool)."""
    a = {k: getattr(v, case) for k, v in ASSUMPTIONS.items()}
    shift = a["materials_share_shift"]

    def rescale(row, field):
        share = row["materials_share"]
        return row[field] * max(share + shift, 0) / share if share else 0.0

    worked = a["worked_share"]
    new_pipeline = worked * sum(rescale(r, "market_potential_gbp") for r in items if r["newly_covered"])
    expected_revenue = worked * sum(rescale(r, "score") for r in items)
    hours_needed = worked * len(items) * a["hours_per_item"]
    rep_week = selling_hours_per_week * a["weeks"]
    hours_freed = stale_open_opps * (a["stale_chase_hours_per_week"] * a["weeks"] - a["stale_close_hours"])
    return {
        "items_worked": worked * len(items),
        "new_pipeline_gbp": new_pipeline,
        "expected_revenue_gbp": expected_revenue,
        "fte_needed": hours_needed / rep_week,
        "fte_freed_by_closing_stale": max(hours_freed, 0) / rep_week,
    }
