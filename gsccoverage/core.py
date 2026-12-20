"""Measure how much of a Search Console performance export is hidden.

Reads the CSV files of a Performance report export (the zip from
Export > Download CSV), works out which file is which from its content,
and compares the itemized tables with the chart totals.
"""

import csv
import math
import io
import os
import re
import zipfile

UI_ROW_CAP = 1000

DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{1,2}[/.]\d{1,2}[/.]\d{4})$")
DEVICE_WORDS = {"desktop", "mobile", "tablet", "ordinateur", "tablette", "computer",
                "ordenador", "móvil", "movil", "tableta", "dispositivo móvil",
                "mobilgerät", "tablet-computer", "computador", "celular"}
KEYWORDS = {
    "queries": ("quer", "requ", "consult", "suchanfrag", "zoekopdr", "pesquis", "ricerc"),
    "pages": ("page", "pagin", "seite", "url"),
    "countries": ("countr", "pays", "país", "pais", "land", "paes", "paese"),
    "devices": ("device", "appareil", "dispositiv", "gerät", "gerat", "apparaat"),
    "appearance": ("appear", "apparence", "aspect", "darstellung", "aparien", "aparên", "weergave"),
    "dates": ("date", "fecha", "datum", "data"),
    "filters": ("filter", "filtre", "filtro"),
}


def parse_number(text, integer=False):
    s = str(text).strip().replace("\u00a0", "").replace("\u202f", "").replace(" ", "").replace("%", "")
    if s in ("", "-", "—"):
        return 0.0
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if integer else s.replace(",", ".")
    elif "." in s and integer and re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        raise ValueError("not a number: %r" % text)


def read_csv_text(text):
    text = text.lstrip("\ufeff")
    first = text.split("\n", 1)[0]
    delim = ";" if first.count(";") > first.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    return rows


def load_export(path_or_paths):
    """Return {filename: rows} from a zip, a folder or a list of CSV paths."""
    paths = path_or_paths if isinstance(path_or_paths, (list, tuple)) else [path_or_paths]
    files = {}
    for p in paths:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if name.lower().endswith(".csv"):
                    with open(os.path.join(p, name), encoding="utf-8-sig") as fh:
                        files[name] = read_csv_text(fh.read())
        elif zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                for name in sorted(z.namelist()):
                    if name.lower().endswith(".csv"):
                        files[os.path.basename(name)] = read_csv_text(z.read(name).decode("utf-8-sig"))
        else:
            with open(p, encoding="utf-8-sig") as fh:
                files[os.path.basename(p)] = read_csv_text(fh.read())
    return files


def _iso(d):
    m = re.match(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$", d)
    return "%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1))) if m else d


def _kw(text, kind):
    t = text.lower()
    return any(k in t for k in KEYWORDS[kind])


def classify(name, rows):
    if not rows or len(rows[0]) < 3:
        return "filters"
    header, body = rows[0], rows[1:]
    values = [r[0].strip() for r in body if r]
    if not values:
        return "empty"
    n = len(values)
    if sum(1 for v in values if DATE_RE.match(v)) >= 0.8 * n:
        return "dates"
    if sum(1 for v in values if v.lower().startswith(("http://", "https://"))) >= 0.8 * n:
        return "pages"
    if n <= 5 and all(v.lower() in DEVICE_WORDS for v in values):
        return "devices"
    label = header[0] + " " + os.path.splitext(name)[0]
    for kind in ("queries", "countries", "appearance", "devices"):
        if _kw(label, kind):
            return kind
    return "unknown"


def _table(rows):
    """Rows as (key, clicks, impressions). Columns found by header, else positions 1 and 2."""
    header = [h.strip().lower() for h in rows[0]]
    ci, ii = 1, 2
    for i, h in enumerate(header):
        if h.startswith(("click", "clic", "klick", "cliq")):
            ci = i
        elif h.startswith(("impr",)):
            ii = i
    out = []
    for r in rows[1:]:
        if len(r) <= max(ci, ii):
            continue
        out.append((r[0].strip(), parse_number(r[ci], True), parse_number(r[ii], True)))
    return out


def analyze(files):
    kinds = {}
    for name, rows in files.items():
        kind = classify(name, rows)
        if kind in ("filters", "empty"):
            continue
        if kind in kinds:
            kinds.setdefault("_extra", []).append(name)
            continue
        kinds[kind] = (name, _table(rows))
    unknown = [k for k in list(kinds) if k == "unknown"]
    if "queries" not in kinds and unknown:
        kinds["queries"] = kinds.pop("unknown")

    report = {"files": {k: v[0] for k, v in kinds.items() if k != "_extra"}, "warnings": []}
    if "dates" not in kinds:
        report["warnings"].append("No Dates table found: chart totals are unknown, so hidden shares cannot be measured.")
        return report

    dates = kinds["dates"][1]
    total_c = sum(r[1] for r in dates)
    total_i = sum(r[2] for r in dates)
    iso = sorted(_iso(r[0]) for r in dates)
    report["period"] = {"days": len(dates), "first": iso[0], "last": iso[-1]}
    report["totals"] = {"clicks": int(total_c), "impressions": int(total_i)}

    def share(part, whole):
        # half-up rounding, identical in the JavaScript port
        return math.floor(1000.0 * part / whole + 0.5) / 10 if whole else None

    if "queries" in kinds:
        q = kinds["queries"][1]
        qc, qi = sum(r[1] for r in q), sum(r[2] for r in q)
        capped = len(q) >= UI_ROW_CAP
        top10 = sum(r[1] for r in sorted(q, key=lambda r: -r[1])[:10])
        report["queries"] = {
            "rows": len(q),
            "row_cap_reached": capped,
            "clicks_listed": int(qc),
            "impressions_listed": int(qi),
            "clicks_listed_pct": share(qc, total_c),
            "impressions_listed_pct": share(qi, total_i),
            "clicks_hidden": int(max(total_c - qc, 0)),
            "impressions_hidden": int(max(total_i - qi, 0)),
            "clicks_hidden_pct": share(max(total_c - qc, 0), total_c),
            "impressions_hidden_pct": share(max(total_i - qi, 0), total_i),
            "hidden_is": "anonymized queries and queries beyond the 1,000-row limit" if capped else "anonymized queries",
            "top10_clicks_pct_of_listed": share(top10, qc),
            "rows_without_clicks": sum(1 for r in q if r[1] == 0),
        }
        if qc > total_c:
            report["warnings"].append("Listed query clicks exceed the chart total: the Queries file may come from another period or filter.")

    if "pages" in kinds:
        p = kinds["pages"][1]
        pc, pi = sum(r[1] for r in p), sum(r[2] for r in p)
        report["pages"] = {
            "rows": len(p),
            "row_cap_reached": len(p) >= UI_ROW_CAP,
            "clicks_listed_pct": share(pc, total_c),
            "impressions_listed_pct": share(pi, total_i),
            "note": "Page rows can add up to more than the chart total, because grouping by page counts one impression per URL shown.",
        }

    for kind in ("countries", "devices"):
        if kind in kinds:
            t = kinds[kind][1]
            c = sum(r[1] for r in t)
            report[kind] = {"rows": len(t), "clicks_vs_chart_pct": share(c, total_c)}
            if total_c and abs(c - total_c) / total_c > 0.02 and not (kind == "countries" and len(t) >= UI_ROW_CAP):
                report["warnings"].append(
                    "%s clicks differ from the chart total by more than 2%%: the export may mix periods or filters." % kind.capitalize())

    if "_extra" in kinds:
        report["warnings"].append("Ignored duplicate tables: " + ", ".join(kinds["_extra"]))
    return report
