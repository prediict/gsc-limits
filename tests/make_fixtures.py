"""Build the synthetic exports in tests/fixtures. Deterministic. Run: python tests/make_fixtures.py"""

import io
import os
import random
import zipfile
from datetime import date, timedelta

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def build(seed, n_queries, anonymized_share, lang):
    rnd = random.Random(seed)
    days = [date(2026, 9, 1) + timedelta(d) for d in range(91)]
    # query universe: Zipf-like clicks
    queries = []
    for i in range(n_queries):
        c = int(4000 / (i + 1) ** 1.05)
        imp = int(c * rnd.uniform(15, 60)) + rnd.randint(5, 400)
        queries.append(("query %d" % i if lang == "en" else "requête %d" % i, c, imp, 1 + rnd.random() * 30))
    listed = queries[:1000]
    q_clicks = sum(q[1] for q in queries)
    q_impr = sum(q[2] for q in queries)
    total_c = int(q_clicks / (1 - anonymized_share))
    total_i = int(q_impr / (1 - anonymized_share * 1.6))
    # spread totals across days exactly
    def spread(total):
        w = [rnd.uniform(0.7, 1.3) for _ in days]
        s = sum(w)
        vals = [int(total * x / s) for x in w]
        vals[-1] += total - sum(vals)
        return vals
    dc, di = spread(total_c), spread(total_i)
    weights = [1 / (i + 1) ** 1.2 for i in range(300)]
    ws = sum(weights)
    pages = [("https://www.example.com/p%d" % i, int(total_c * 0.97 * w / ws), int(total_i * 1.04 * w / ws), 8.0) for i, w in enumerate(weights)]
    devices = [("Desktop" if lang == "en" else "Ordinateur", total_c * 6 // 10, total_i // 2, 7.0),
               ("Mobile", total_c - total_c * 6 // 10 - 40, total_i - total_i // 2 - 900, 9.0),
               ("Tablet" if lang == "en" else "Tablette", 40, 900, 11.0)]

    if lang == "en":
        names = {"q": ("Queries.csv", "Top queries"), "p": ("Pages.csv", "Top pages"),
                 "d": ("Dates.csv", "Date"), "v": ("Devices.csv", "Device"), "f": ("Filters.csv", "Filter")}
        head = ["Clicks", "Impressions", "CTR", "Position"]
        sep, dec = ",", "."
        fmt_date = lambda d: d.isoformat()
    else:
        names = {"q": ("Requêtes.csv", "Requêtes les plus fréquentes"), "p": ("Pages.csv", "Pages les plus populaires"),
                 "d": ("Dates.csv", "Date"), "v": ("Appareils.csv", "Appareil"), "f": ("Filtres.csv", "Filtre")}
        head = ["Clics", "Impressions", "CTR", "Position"]
        sep, dec = ";", ","
        fmt_date = lambda d: d.strftime("%d/%m/%Y")

    def num(x, nd):
        return ("%.*f" % (nd, x)).replace(".", dec)

    def table(rows, key_fmt=lambda k: k):
        lines = []
        for k, c, i, pos in rows:
            ctr = num(100.0 * c / i if i else 0, 2) + "%"
            lines.append(sep.join(['"%s"' % key_fmt(k), str(c), str(i), ctr, num(pos, 1)]))
        return lines

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        def put(key, lines):
            name, first = names[key]
            z.writestr(name, "\ufeff" + "\n".join([sep.join([first] + head)] + lines) + "\n")
        put("q", table(listed))
        put("p", table(pages))
        put("d", table([(d, dc[k], di[k], 10.0) for k, d in enumerate(days)], fmt_date))
        put("v", table(devices))
        z.writestr(names["f"][0], sep.join([names["f"][1], "Valeur" if lang == "fr" else "Value"]) + "\n" + sep.join(["Search type" if lang == "en" else "Type de recherche", "Web"]) + "\n")
    expected = {"total_clicks": total_c, "listed_clicks": sum(q[1] for q in listed), "listed_rows": len(listed)}
    return out.getvalue(), expected


if __name__ == "__main__":
    import json
    os.makedirs(HERE, exist_ok=True)
    exp = {}
    for name, seed, n, share, lang in (("export-en-large.zip", 1, 4200, 0.22, "en"),
                                       ("export-fr-small.zip", 2, 640, 0.31, "fr")):
        data, e = build(seed, n, share, lang)
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(data)
        exp[name] = e
    with open(os.path.join(HERE, "expected.json"), "w") as fh:
        json.dump(exp, fh, indent=2)
    print(json.dumps(exp, indent=2))
