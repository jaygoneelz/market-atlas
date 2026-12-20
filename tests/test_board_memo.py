import json
from pathlib import Path

from pypdf import PdfReader

from atlas.report.board_memo import build

DATA = Path(__file__).resolve().parents[1] / "app/public/data"


def test_memo_is_two_pages_and_quotes_the_snapshot(tmp_path):
    out = tmp_path / "memo.pdf"
    build(DATA, out)
    pages = PdfReader(out).pages
    assert len(pages) == 2
    text = " ".join(" ".join(p.extract_text().split()) for p in pages)
    s = json.loads((DATA / "summary.json").read_text())
    assert f"{s['opportunities']:,}" in text
    assert f"{s['match_eval']['auto_correct']} of {s['match_eval']['auto_links']}" in text
    assert "Synthetic CRM" in text
