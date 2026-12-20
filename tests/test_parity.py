"""Python and JavaScript must give the same report. Needs node. Run: python tests/test_parity.py"""

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gsccoverage.core import analyze, load_export, read_csv_text  # noqa: E402

JS = os.path.join(ROOT, "js", "gsccoverage.js")
NODE = """
const g = require(process.argv[1]);
const files = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const rows = {};
for (const [k, v] of Object.entries(files)) rows[k] = g.readCsvText(v);
process.stdout.write(JSON.stringify(g.analyze(rows)));
"""


def raw_texts(zpath):
    import zipfile
    with zipfile.ZipFile(zpath) as z:
        return {os.path.basename(n): z.read(n).decode("utf-8-sig") for n in z.namelist() if n.endswith(".csv")}


def run_js(texts):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(texts, fh)
        path = fh.name
    try:
        out = subprocess.run(["node", "-e", NODE, JS, path], capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(path)
    return json.loads(out)


cases = []
fix = os.path.join(ROOT, "tests", "fixtures")
for name in sorted(os.listdir(fix)):
    if name.endswith(".zip"):
        cases.append((name, raw_texts(os.path.join(fix, name))))
t = raw_texts(os.path.join(fix, "export-fr-small.zip"))
d = [k for k in t if k.startswith("Dates")][0]
t[d] = "\n".join(t[d].split("\n")[:10])
cases.append(("truncated dates", t))
cases.append(("no dates", {"Queries.csv": "Top queries,Clicks,Impressions,CTR,Position\na,1,2,50%,3\n"}))

for label, texts in cases:
    py = analyze({k: read_csv_text(v) for k, v in texts.items()})
    js = run_js(texts)
    py = json.loads(json.dumps(py))
    assert py == js, "%s\npython: %s\njs:     %s" % (label, py, js)
    print("same  ", label)

assert analyze(load_export(os.path.join(fix, "export-en-large.zip")))["queries"]["rows"] == 1000
print("parity OK")
