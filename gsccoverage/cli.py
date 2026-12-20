"""gsc-coverage EXPORT : measure the hidden share of a Search Console performance export."""

import argparse
import json
import sys

from .core import analyze, load_export


def _fmt(n):
    return "{:,}".format(n)


def render(r):
    out = []
    if "totals" in r:
        p, t = r["period"], r["totals"]
        out.append("Period          %s to %s (%d days)" % (p["first"], p["last"], p["days"]))
        out.append("Chart totals    %s clicks, %s impressions" % (_fmt(t["clicks"]), _fmt(t["impressions"])))
    q = r.get("queries")
    if q:
        out.append("")
        out.append("Queries table   %d rows%s" % (q["rows"], "  (1,000-row limit reached)" if q["row_cap_reached"] else ""))
        out.append("  listed        %s%% of clicks, %s%% of impressions" % (q["clicks_listed_pct"], q["impressions_listed_pct"]))
        out.append("  hidden        %s clicks (%s%%), %s impressions (%s%%)" % (
            _fmt(q["clicks_hidden"]), q["clicks_hidden_pct"], _fmt(q["impressions_hidden"]), q["impressions_hidden_pct"]))
        out.append("  hidden is     " + q["hidden_is"])
        out.append("  top 10        %s%% of listed clicks" % q["top10_clicks_pct_of_listed"])
        out.append("  no clicks     %d of %d listed queries" % (q["rows_without_clicks"], q["rows"]))
    pg = r.get("pages")
    if pg:
        out.append("")
        out.append("Pages table     %d rows%s, %s%% of clicks, %s%% of impressions" % (
            pg["rows"], "  (1,000-row limit reached)" if pg["row_cap_reached"] else "",
            pg["clicks_listed_pct"], pg["impressions_listed_pct"]))
    for k in ("countries", "devices"):
        if k in r:
            out.append("%-15s %d rows, %s%% of chart clicks" % (k.capitalize(), r[k]["rows"], r[k]["clicks_vs_chart_pct"]))
    if q:
        out.append("")
        if q["row_cap_reached"]:
            out.append("The export stops at 1,000 queries, so the hidden share mixes anonymized queries and the long tail")
            out.append("beyond row 1,000. The Search Console API (up to 50,000 rows a day) or the BigQuery export would")
            out.append("separate the two.")
        else:
            out.append("Fewer than 1,000 queries are listed, so the whole hidden share is anonymized queries. No export")
            out.append("shows their text; the BigQuery bulk export only counts them as rows without a query.")
    for w in r.get("warnings", []):
        out.append("warning: " + w)
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gsc-coverage", description=__doc__.strip())
    ap.add_argument("export", nargs="+", help="the export zip, the unzipped folder, or the CSV files")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    try:
        report = analyze(load_export(args.export))
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
    return 1 if "totals" not in report else 0


if __name__ == "__main__":
    sys.exit(main())
