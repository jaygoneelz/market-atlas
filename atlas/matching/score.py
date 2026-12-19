import re

from rapidfuzz.distance import JaroWinkler
from rapidfuzz.fuzz import token_set_ratio

NAME_WEIGHT_WITH_POSTCODE = 0.7
POSTCODE_WEIGHT = 0.3
NO_POSTCODE_FACTOR = 0.92
AUTO_LINK = 0.90
REVIEW = 0.70
AMBIGUITY_MARGIN = 0.02


def name_similarity(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 0.0
    return 0.5 * token_set_ratio(a, b) / 100 + 0.5 * JaroWinkler.similarity(a, b)


def postcode_score(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    if a == b:
        return 1.0
    da, db = a.split(" ")[0], b.split(" ")[0]
    if da == db:
        return 0.7
    if _area(da) == _area(db):
        return 0.3
    return 0.0


def _area(district: str) -> str:
    return re.match(r"[A-Z]+", district).group(0) if re.match(r"[A-Z]+", district) else district


def confidence(name_a, name_b, pc_a, pc_b) -> float:
    ns = name_similarity(name_a, name_b)
    ps = postcode_score(pc_a, pc_b)
    if ps is None:
        return round(ns * NO_POSTCODE_FACTOR, 4)
    return round(NAME_WEIGHT_WITH_POSTCODE * ns + POSTCODE_WEIGHT * ps, 4)


def band(conf: float | None, ambiguous: bool = False) -> str:
    if conf is None or conf < REVIEW:
        return "no_match"
    if conf >= AUTO_LINK and not ambiguous:
        return "auto"
    return "review"
