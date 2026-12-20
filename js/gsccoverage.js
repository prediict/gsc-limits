/* gsc-coverage, JavaScript port of gsccoverage/core.py. Same rules, same numbers.
   Browser: window.GscCoverage. Node: require('./gsccoverage.js'). */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.GscCoverage = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var UI_ROW_CAP = 1000;
  var DATE_RE = /^(\d{4}-\d{2}-\d{2}|\d{1,2}[\/.]\d{1,2}[\/.]\d{4})$/;
  var DEVICE_WORDS = ["desktop", "mobile", "tablet", "ordinateur", "tablette", "computer",
    "ordenador", "móvil", "movil", "tableta", "dispositivo móvil",
    "mobilgerät", "tablet-computer", "computador", "celular"];
  var KEYWORDS = {
    queries: ["quer", "requ", "consult", "suchanfrag", "zoekopdr", "pesquis", "ricerc"],
    countries: ["countr", "pays", "país", "pais", "land", "paes", "paese"],
    devices: ["device", "appareil", "dispositiv", "gerät", "gerat", "apparaat"],
    appearance: ["appear", "apparence", "aspect", "darstellung", "aparien", "aparên", "weergave"]
  };

  function parseNumber(text, integer) {
    var s = String(text).trim().replace(/[\u00a0\u202f %]/g, "");
    if (s === "" || s === "-" || s === "—") return 0;
    var hasC = s.indexOf(",") >= 0, hasD = s.indexOf(".") >= 0;
    if (hasC && hasD) {
      if (s.lastIndexOf(",") > s.lastIndexOf(".")) s = s.replace(/\./g, "").replace(",", ".");
      else s = s.replace(/,/g, "");
    } else if (hasC) {
      s = integer ? s.replace(/,/g, "") : s.replace(/,/g, ".");
    } else if (hasD && integer && /^\d{1,3}(\.\d{3})+$/.test(s)) {
      s = s.replace(/\./g, "");
    }
    var v = Number(s);
    if (isNaN(v)) throw new Error("not a number: " + text);
    return v;
  }

  function readCsvText(text) {
    text = text.replace(/^\ufeff/, "");
    var first = text.split("\n", 1)[0];
    var delim = (first.split(";").length > first.split(",").length) ? ";" : ",";
    var rows = [], row = [], cell = "", q = false;
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (q) {
        if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; }
        else cell += ch;
      } else if (ch === '"') q = true;
      else if (ch === delim) { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && text[i + 1] === "\n") i++;
        row.push(cell); cell = "";
        if (row.some(function (c) { return c.trim() !== ""; })) rows.push(row);
        row = [];
      } else cell += ch;
    }
    if (cell !== "" || row.length) { row.push(cell); if (row.some(function (c) { return c.trim() !== ""; })) rows.push(row); }
    return rows;
  }

  function kw(text, kind) {
    var t = text.toLowerCase();
    return KEYWORDS[kind].some(function (k) { return t.indexOf(k) >= 0; });
  }

  function stem(name) { var i = name.lastIndexOf("."); return i > 0 ? name.slice(0, i) : name; }

  function classify(name, rows) {
    if (!rows.length || rows[0].length < 3) return "filters";
    var header = rows[0], values = rows.slice(1).filter(function (r) { return r.length; }).map(function (r) { return r[0].trim(); });
    if (!values.length) return "empty";
    var n = values.length;
    if (values.filter(function (v) { return DATE_RE.test(v); }).length >= 0.8 * n) return "dates";
    if (values.filter(function (v) { var l = v.toLowerCase(); return l.indexOf("http://") === 0 || l.indexOf("https://") === 0; }).length >= 0.8 * n) return "pages";
    if (n <= 5 && values.every(function (v) { return DEVICE_WORDS.indexOf(v.toLowerCase()) >= 0; })) return "devices";
    var label = header[0] + " " + stem(name);
    var kinds = ["queries", "countries", "appearance", "devices"];
    for (var i = 0; i < kinds.length; i++) if (kw(label, kinds[i])) return kinds[i];
    return "unknown";
  }

  function table(rows) {
    var header = rows[0].map(function (h) { return h.trim().toLowerCase(); });
    var ci = 1, ii = 2;
    header.forEach(function (h, i) {
      if (/^(click|clic|klick|cliq)/.test(h)) ci = i;
      else if (/^impr/.test(h)) ii = i;
    });
    var out = [];
    rows.slice(1).forEach(function (r) {
      if (r.length <= Math.max(ci, ii)) return;
      out.push([r[0].trim(), parseNumber(r[ci], true), parseNumber(r[ii], true)]);
    });
    return out;
  }

  function iso(d) {
    var m = /^(\d{1,2})[\/.](\d{1,2})[\/.](\d{4})$/.exec(d);
    if (!m) return d;
    var p = function (x) { return ("0" + parseInt(x, 10)).slice(-2); };
    return m[3] + "-" + p(m[2]) + "-" + p(m[1]);
  }

  function sum(rows, k) { return rows.reduce(function (a, r) { return a + r[k]; }, 0); }
  function share(part, whole) { return whole ? Math.floor(1000 * part / whole + 0.5) / 10 : null; }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  // files: {name: rows}
  function analyze(files) {
    var kinds = {}, extra = [];
    Object.keys(files).sort().forEach(function (name) {
      var rows = files[name], kind = classify(name, rows);
      if (kind === "filters" || kind === "empty") return;
      if (kinds[kind]) { extra.push(name); return; }
      kinds[kind] = [name, table(rows)];
    });
    if (!kinds.queries && kinds.unknown) { kinds.queries = kinds.unknown; delete kinds.unknown; }
    var report = { files: {}, warnings: [] };
    Object.keys(kinds).forEach(function (k) { report.files[k] = kinds[k][0]; });
    if (!kinds.dates) {
      report.warnings.push("No Dates table found: chart totals are unknown, so hidden shares cannot be measured.");
      return report;
    }
    var dates = kinds.dates[1];
    var totalC = sum(dates, 1), totalI = sum(dates, 2);
    var isoD = dates.map(function (r) { return iso(r[0]); }).sort();
    report.period = { days: dates.length, first: isoD[0], last: isoD[isoD.length - 1] };
    report.totals = { clicks: Math.trunc(totalC), impressions: Math.trunc(totalI) };

    if (kinds.queries) {
      var q = kinds.queries[1], qc = sum(q, 1), qi = sum(q, 2), capped = q.length >= UI_ROW_CAP;
      var top10 = q.slice().sort(function (a, b) { return b[1] - a[1]; }).slice(0, 10);
      report.queries = {
        rows: q.length,
        row_cap_reached: capped,
        clicks_listed: Math.trunc(qc),
        impressions_listed: Math.trunc(qi),
        clicks_listed_pct: share(qc, totalC),
        impressions_listed_pct: share(qi, totalI),
        clicks_hidden: Math.trunc(Math.max(totalC - qc, 0)),
        impressions_hidden: Math.trunc(Math.max(totalI - qi, 0)),
        clicks_hidden_pct: share(Math.max(totalC - qc, 0), totalC),
        impressions_hidden_pct: share(Math.max(totalI - qi, 0), totalI),
        hidden_is: capped ? "anonymized queries and queries beyond the 1,000-row limit" : "anonymized queries",
        top10_clicks_pct_of_listed: share(sum(top10, 1), qc),
        rows_without_clicks: q.filter(function (r) { return r[1] === 0; }).length
      };
      if (qc > totalC) report.warnings.push("Listed query clicks exceed the chart total: the Queries file may come from another period or filter.");
    }
    if (kinds.pages) {
      var p = kinds.pages[1];
      report.pages = {
        rows: p.length,
        row_cap_reached: p.length >= UI_ROW_CAP,
        clicks_listed_pct: share(sum(p, 1), totalC),
        impressions_listed_pct: share(sum(p, 2), totalI),
        note: "Page rows can add up to more than the chart total, because grouping by page counts one impression per URL shown."
      };
    }
    ["countries", "devices"].forEach(function (k) {
      if (!kinds[k]) return;
      var t = kinds[k][1], c = sum(t, 1);
      report[k] = { rows: t.length, clicks_vs_chart_pct: share(c, totalC) };
      if (totalC && Math.abs(c - totalC) / totalC > 0.02 && !(k === "countries" && t.length >= UI_ROW_CAP))
        report.warnings.push(cap(k) + " clicks differ from the chart total by more than 2%: the export may mix periods or filters.");
    });
    if (extra.length) report.warnings.push("Ignored duplicate tables: " + extra.join(", "));
    return report;
  }

  // Minimal zip reader for the browser (stored or deflated entries), using DecompressionStream.
  async function unzip(buffer) {
    var dv = new DataView(buffer), u8 = new Uint8Array(buffer), out = {};
    var eocd = -1;
    for (var i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("not a zip file");
    var count = dv.getUint16(eocd + 10, true), off = dv.getUint32(eocd + 16, true);
    var dec = new TextDecoder("utf-8");
    for (var n = 0; n < count; n++) {
      if (dv.getUint32(off, true) !== 0x02014b50) throw new Error("bad zip directory");
      var method = dv.getUint16(off + 10, true), csize = dv.getUint32(off + 20, true);
      var nlen = dv.getUint16(off + 28, true), elen = dv.getUint16(off + 30, true), clen = dv.getUint16(off + 32, true);
      var lho = dv.getUint32(off + 42, true);
      var name = dec.decode(u8.subarray(off + 46, off + 46 + nlen));
      off += 46 + nlen + elen + clen;
      if (!/\.csv$/i.test(name)) continue;
      var start = lho + 30 + dv.getUint16(lho + 26, true) + dv.getUint16(lho + 28, true);
      var data = u8.subarray(start, start + csize), bytes;
      if (method === 0) bytes = data;
      else if (method === 8) {
        var ds = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
        bytes = new Uint8Array(await new Response(ds).arrayBuffer());
      } else throw new Error("unsupported compression in " + name);
      out[name.split("/").pop()] = readCsvText(dec.decode(bytes));
    }
    return out;
  }

  return { analyze: analyze, classify: classify, parseNumber: parseNumber, readCsvText: readCsvText, unzip: unzip, UI_ROW_CAP: UI_ROW_CAP };
});
