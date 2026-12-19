"""Move reps between territories, headcount fixed, so potential per rep evens out."""
import math
from dataclasses import dataclass

MIN_REPS = 2          # keep at least two reps anywhere so existing accounts stay covered (assumption)
MAX_CHANGE = 0.5      # no territory gains or loses more than half its current team in one move (assumption)


@dataclass
class Territory:
    territory_id: str
    reps: int
    potential: float


def bounds(t: Territory) -> tuple[int, int]:
    lo = max(MIN_REPS, math.ceil(t.reps * (1 - MAX_CHANGE)))
    hi = max(lo, math.floor(t.reps * (1 + MAX_CHANGE)))
    return lo, hi


def allocate(territories: list[Territory]) -> dict[str, int]:
    """Proportional to potential within each territory's bounds, then whole reps by largest remainder."""
    total = sum(t.reps for t in territories)
    b = {t.territory_id: bounds(t) for t in territories}
    if sum(lo for lo, _ in b.values()) > total or sum(hi for _, hi in b.values()) < total:
        raise ValueError("bounds can't be met with the current headcount")

    def filled(lam: float) -> dict[str, float]:
        return {t.territory_id: min(max(lam * t.potential, b[t.territory_id][0]), b[t.territory_id][1]) for t in territories}

    lo_l, hi_l = 0.0, 1.0
    while sum(filled(hi_l).values()) < total:
        hi_l *= 2
    for _ in range(200):
        mid = (lo_l + hi_l) / 2
        if sum(filled(mid).values()) < total:
            lo_l = mid
        else:
            hi_l = mid
    ideal = filled(hi_l)
    whole = {k: max(b[k][0], min(b[k][1], math.floor(v))) for k, v in ideal.items()}
    spare = total - sum(whole.values())
    order = sorted(ideal, key=lambda k: (ideal[k] - math.floor(ideal[k]), k), reverse=True)
    i = 0
    while spare != 0 and i < 10 * len(order):
        k = order[i % len(order)]
        if spare > 0 and whole[k] < b[k][1]:
            whole[k] += 1
            spare -= 1
        elif spare < 0 and whole[k] > b[k][0]:
            whole[k] -= 1
            spare += 1
        i += 1
    return whole


def spread(territories: list[Territory], reps: dict[str, int]) -> dict[str, float]:
    per_rep = [t.potential / reps[t.territory_id] for t in territories]
    weights = [reps[t.territory_id] for t in territories]
    return {"max_min_ratio": max(per_rep) / min(per_rep) if min(per_rep) > 0 else math.inf,
            "gini": weighted_gini(per_rep, weights)}


def weighted_gini(values: list[float], weights: list[float]) -> float:
    """Gini of potential per rep, counting each rep once."""
    pairs = sorted(zip(values, weights))
    total_w = sum(weights)
    total_vw = sum(v * w for v, w in pairs)
    if total_vw == 0:
        return 0.0
    cum_w = cum_vw = area = 0.0
    for v, w in pairs:
        prev = cum_vw
        cum_w += w
        cum_vw += v * w
        area += (w / total_w) * (prev + cum_vw) / total_vw
    return 1 - area
