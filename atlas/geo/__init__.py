import re

ITL1 = {
    "TLC": "North East", "TLD": "North West", "TLE": "Yorkshire and The Humber", "TLF": "East Midlands",
    "TLG": "West Midlands", "TLH": "East of England", "TLI": "London", "TLJ": "South East",
    "TLK": "South West", "TLL": "Wales", "TLM": "Scotland", "TLN": "Northern Ireland",
}
NAME_TO_ITL1 = {v.lower(): k for k, v in ITL1.items()} | {"yorkshire and the humber": "TLE", "east": "TLH", "eastern": "TLH"}

_POSTCODE = re.compile(r"^([A-Z]{1,2}[0-9][0-9A-Z]?)\s*([0-9][A-Z]{2})$")
_IN_TEXT = re.compile(r"\b([A-Z]{1,2}[0-9][0-9A-Z]?)\s*([0-9][A-Z]{2})\b")


def normalise_postcode(raw: str | None) -> str | None:
    if not raw:
        return None
    s = re.sub(r"[^A-Z0-9]", "", raw.upper())
    m = _POSTCODE.match(s[:-3] + " " + s[-3:]) if len(s) >= 5 else None
    return f"{m.group(1)} {m.group(2)}" if m else None


def postcode_in_text(text: str | None) -> str | None:
    if not text:
        return None
    hits = _IN_TEXT.findall(text.upper())
    return f"{hits[-1][0]} {hits[-1][1]}" if hits else None


def postcode_district(pc: str | None) -> str | None:
    return pc.split(" ")[0] if pc else None


def region_code_to_itl1(code: str | None) -> str | None:
    """FTS uses NUTS-style codes (UKD, UKD34) and newer ITL codes (TLD); both share the letter."""
    if not code:
        return None
    code = code.strip().upper()
    if len(code) >= 3 and code[:2] in ("UK", "TL") and code[2] in "CDEFGHIJKLMN":
        return "TL" + code[2]
    return NAME_TO_ITL1.get(code.lower())
