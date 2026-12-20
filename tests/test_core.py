"""Run: python tests/test_core.py"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gsccoverage.core import analyze, classify, load_export, parse_number, read_csv_text  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
EXPECTED = json.load(open(os.path.join(FIX, "expected.json")))


def test_numbers():
    cases = [("1,234", True, 1234), ("1 234", True, 1234), ("1\u202f234", True, 1234), ("1.234", True, 1234),
             ("3.2%", False, 3.2), ("3,2 %", False, 3.2), ("8,5", False, 8.5), ("1.234,5", False, 1234.5),
             ("1,234.5", False, 1234.5), ("0", True, 0), ("-", True, 0)]
    for text, integer, want in cases:
        got = parse_number(text, integer)
        assert abs(got - want) < 1e-9, (text, got, want)


def test_classify_by_content():
    assert classify("x.csv", read_csv_text("Date,Clicks,Impressions,CTR,Position\n2026-01-01,1,2,50%,3\n")) == "dates"
    assert classify("x.csv", read_csv_text("Jour;Clics;Impressions;CTR;Position\n01/02/2026;1;2;50%;3\n")) == "dates"
    assert classify("x.csv", read_csv_text("A,Clicks,Impressions,CTR,Position\nhttps://a.example/,1,2,50%,3\n")) == "pages"
    assert classify("x.csv", read_csv_text("A,Clicks,Impressions,CTR,Position\nDesktop,1,2,50%,3\nMobile,1,2,1%,2\n")) == "devices"
    assert classify("Filters.csv", read_csv_text("Filter,Value\nSearch type,Web\n")) == "filters"
    assert classify("Requêtes.csv", read_csv_text("Requêtes les plus fréquentes;Clics;Impressions;CTR;Position\nabc;1;2;1%;3\n")) == "queries"


def check(name):
    r = analyze(load_export(os.path.join(FIX, name)))
    e = EXPECTED[name]
    q = r["queries"]
    assert r["totals"]["clicks"] == e["total_clicks"], r["totals"]
    assert q["clicks_listed"] == e["listed_clicks"]
    assert q["rows"] == e["listed_rows"]
    assert q["clicks_hidden"] == e["total_clicks"] - e["listed_clicks"]
    assert r["period"] == {"days": 91, "first": "2026-09-01", "last": "2026-11-30"}, r["period"]
    assert not r["warnings"], r["warnings"]
    return r


def test_english_large_export():
    r = check("export-en-large.zip")
    assert r["queries"]["row_cap_reached"] is True
    assert "1,000-row" in r["queries"]["hidden_is"]
    assert r["devices"]["clicks_vs_chart_pct"] == 100.0


def test_french_small_export():
    r = check("export-fr-small.zip")
    assert r["queries"]["row_cap_reached"] is False
    assert r["queries"]["hidden_is"] == "anonymized queries"
    assert set(r["files"]) == {"queries", "pages", "dates", "devices"}, r["files"]


def test_missing_dates():
    r = analyze({"Queries.csv": read_csv_text("Top queries,Clicks,Impressions,CTR,Position\na,1,2,50%,3\n")})
    assert "totals" not in r and r["warnings"]


def test_mismatched_files_warn():
    files = load_export(os.path.join(FIX, "export-fr-small.zip"))
    dates = [k for k in files if k.startswith("Dates")][0]
    files[dates] = files[dates][:10]  # 9 days only: tables no longer match the chart
    r = analyze(files)
    assert any("exceed" in w or "differ" in w for w in r["warnings"]), r["warnings"]


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for n, f in tests:
        try:
            f()
            print("ok  ", n)
        except AssertionError as e:
            failed += 1
            print("FAIL", n, "\n   ", e)
    print("%d/%d passed" % (len(tests) - failed, len(tests)))
    sys.exit(1 if failed else 0)
