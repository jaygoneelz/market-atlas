import re
import unicodedata

LEGAL_SUFFIXES = [
    "public limited company", "limited liability partnership", "community interest company",
    "limited", "ltd", "plc", "llp", "lp", "cic", "co", "company", "uk", "(uk)", "group", "holdings", "the",
]
_SUFFIX_RE = re.compile(r"\b(" + "|".join(re.escape(s) for s in sorted(LEGAL_SUFFIXES, key=len, reverse=True)) + r")\b")
_TRADING_AS = re.compile(r"\b(t/a|ta|trading as)\b.*$")
_REPLACEMENTS = [(r"&", " and "), (r"\+", " and "), (r"\bbldg\b", "building"), (r"\bconstr\b", "construction"),
                 (r"\bsvcs?\b", "services"), (r"\bcontractors?\b", "contractors"), (r"\bbros\b", "brothers")]


def normalise_name(name: str | None) -> str | None:
    """Lower-case, strip accents, legal suffixes and punctuation so the same company spelled two ways compares equal."""
    if not name:
        return None
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = _TRADING_AS.sub("", s)
    for pat, rep in _REPLACEMENTS:
        s = re.sub(pat, rep, s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = _SUFFIX_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\b([a-z])\s(?=[a-z]\b)", r"\1", s)  # "j c watson" -> "jc watson"
    return s or None


def name_tokens(norm: str | None) -> list[str]:
    return [t for t in (norm or "").split() if len(t) > 1]


STOP_TOKENS = {"and", "of", "services", "construction", "building", "builders", "contractors", "civil", "engineering",
               "developments", "property", "properties", "maintenance", "projects", "solutions", "uk", "london"}


def block_token(norm: str | None) -> str | None:
    """First distinctive token, used as a blocking key."""
    toks = name_tokens(norm)
    for t in toks:
        if t not in STOP_TOKENS:
            return t
    return toks[0] if toks else None
