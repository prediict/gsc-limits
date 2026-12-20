<p align="center">
<img src="https://github.com/prediict.png" width="72" alt="Prediict">
</p>

<h1 align="center">gsc-limits</h1>

<p align="center">
Every documented limit of Google Search Console data, with its source, and a tool that measures how much of your own export is hidden.
</p>

<p align="center">
<a href="https://prediict.github.io/gsc-limits/"><b>Try it in your browser</b></a> ·
<a href="https://huggingface.co/spaces/BlackcatSEO/gsc-coverage">Hugging Face</a> ·
<a href="LIMITS.md">All limits</a> ·
<a href="README.fr.md">Français</a>
</p>

---

The query table in Search Console never adds up to the clicks in the chart above it. Two things cause the gap. Queries that too few people typed are anonymized and get no row anywhere. And the interface lists at most 1,000 rows, so on a site with a long tail the rest is cut. Most people know this in theory; few know whether the gap on their own site is 5% or 50%.

`gsc-coverage` reads the export you already have and tells you.

```bash
pip install git+https://github.com/prediict/gsc-limits
gsc-coverage ~/Downloads/https___www.example.com_-Performance-on-Search-2026-12-19.zip
```

```
Period          2026-09-01 to 2026-11-30 (91 days)
Chart totals    34,974 clicks, 2,732,047 impressions

Queries table   1000 rows  (1,000-row limit reached)
  listed        72.0% of clicks, 38.1% of impressions
  hidden        9,780 clicks (28.0%), 1,692,146 impressions (61.9%)
  hidden is     anonymized queries and queries beyond the 1,000-row limit
  top 10        44.4% of listed clicks
```

The numbers above come from the synthetic export in [tests/fixtures](tests/fixtures/). The browser version at [prediict.github.io/gsc-limits](https://prediict.github.io/gsc-limits/) runs the same code (a parity test checks that Python and JavaScript return the same report) and never sends the file anywhere.

## How it works

1. In Search Console, open Performance, Search results, pick the dates, then Export, Download CSV. You get a zip with one CSV per tab: queries, pages, countries, devices, search appearance, dates and filters.
2. The tool works out which file is which from its content (dates, URLs, device names) and from the header, in several languages, so a French or German export works too. Numbers with commas, spaces or `%` are read in either convention.
3. The Dates table gives the chart totals, which include anonymized queries. The Queries table gives what is listed. The difference is what you cannot see.
4. If the Queries table has fewer than 1,000 rows, the whole difference is anonymized queries. If it has exactly 1,000, the difference also contains the long tail beyond row 1,000, which the [Search Console API](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) can recover up to 50,000 rows a day.
5. Countries and devices are checked against the chart total. Google exports all data for tables without a query or page dimension, so a large difference means the files come from different periods or filters.

## The limits

[LIMITS.md](LIMITS.md) lists each limit with the Google page that states it, checked on 2026-12-19:

| Limit | Value |
|---|---|
| Rows in the interface and its export | 1,000 |
| Rows per request through the API | 25,000 |
| Rows per day, per property, per search type through the API | 50,000 |
| History kept | 16 months |
| Anonymized queries | No row in the table, the export or the API; flagged rows without text in the BigQuery export |
| Search Analytics quota | 1,200 queries per minute per site |
| URL Inspection quota | 2,000 per day per site |

## Limits of this tool

It measures the gap; it does not fill it. It cannot tell anonymized queries from the long tail when the export is capped at 1,000 rows, and it does not call the API. The CSV layout was tested on synthetic exports in English and French; if your export does not parse, open an [issue](https://github.com/prediict/gsc-limits/issues) with the header line of each file (no data needed).

## Who made this

[Prediict](https://prediict.ai/en/) reads a site's Search Console data through the API, month by month, instead of the capped export. This repository publishes the facts behind that choice and a free way to check them on your own site. The analysis itself stays in Prediict.

Related: [seo-md-spec](https://github.com/prediict/seo-md-spec), an open format for SEO action briefs. By the same team at [BlackCat SEO](https://github.com/blackcat-seo): [leak-atlas](https://github.com/blackcat-seo/leak-atlas), [seo-humanizer](https://github.com/blackcat-seo/seo-humanizer).

## License

Code under the MIT license. [LIMITS.md](LIMITS.md) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
