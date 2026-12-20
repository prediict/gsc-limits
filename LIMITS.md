# Search Console data limits

Every number below comes from a Google page, linked in the last column. Checked on 2026-12-19. If Google changes a limit, open an issue with the new source.

## What you can see

| Limit | Value | Source |
|---|---|---|
| History kept | 16 months, the oldest day drops out every day | [Google Analytics Help, Search Console reports](https://support.google.com/analytics/answer/13682862) |
| Delay before data appears | About 48 hours after collection (final data) | [Google Analytics Help, Search Console reports](https://support.google.com/analytics/answer/13682862) |
| Fresher, partial data | `dataState: all` adds fresh data, `hourly_all` adds a partial hourly breakdown | [Search Analytics API reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) |
| Time zone of dates | Pacific Time | [Search Analytics API reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) |

## What is hidden

| Limit | Value | Source |
|---|---|---|
| Anonymized queries | Queries not issued by more than a few dozen users over two to three months have no row in the table, the export or the API | [Google Search Central blog, data filtering and limits](https://developers.google.com/search/blog/2022/10/performance-data-deep-dive) |
| Chart total vs table | The chart total includes anonymized queries; the sum of the query rows does not, so it is lower | [Google Search Central blog, data filtering and limits](https://developers.google.com/search/blog/2022/10/performance-data-deep-dive) |
| Filters | Adding a query filter drops anonymized queries from the totals | [Search Console Help, Performance report](https://support.google.com/webmasters/answer/7576553) |
| Reports without query or page | Countries, devices and search appearance export all data | [Google Search Central blog, data filtering and limits](https://developers.google.com/search/blog/2022/10/performance-data-deep-dive) |
| Page vs property totals | Grouped by page, every URL in a result counts an impression, so page rows can add up to more than the property total | [Search Console Help, how performance data is calculated](https://support.google.com/webmasters/answer/7042828) |

## How much you can export

| Channel | Ceiling | Source |
|---|---|---|
| Report table and export from the interface | 1,000 rows | [Search Console Help, exporting data](https://support.google.com/webmasters/topic/12920294) |
| Search Analytics API | 25,000 rows per request (default 1,000), paginated with `startRow` | [Search Analytics API reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) |
| Search Analytics API, per day | 50,000 rows per day, per property, per search type, top rows sorted by clicks | [Getting all your performance data](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) |
| Looker Studio connector | Same ceiling as the API | [Google Search Central blog, data filtering and limits](https://developers.google.com/search/blog/2022/10/performance-data-deep-dive) |
| Bulk data export to BigQuery | No 50,000-row ceiling. Anonymized queries are present as rows flagged `is_anonymized_query`, with their clicks but without the query text | [Search Console Help, exporting data](https://support.google.com/webmasters/topic/12920294), [bulk export table schema](https://support.google.com/webmasters/answer/12917991) |

Google's API reference also says the method "does not guarantee to return all data rows but rather top ones".

## API quotas

| Resource | Quota | Source |
|---|---|---|
| Search Analytics | 1,200 queries per minute per site and per user; 40,000 per minute and 30,000,000 per day per project | [Usage limits](https://developers.google.com/webmaster-tools/limits) |
| URL Inspection | 2,000 per day and 600 per minute per site | [Usage limits](https://developers.google.com/webmaster-tools/limits) |
| Everything else | 20 per second and 200 per minute per user | [Usage limits](https://developers.google.com/webmaster-tools/limits) |

## Recent additions to the API

| Field | Available from | Source |
|---|---|---|
| Generative AI scope | 2026-05-18 | [Search Analytics API reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) |
| Branded query classification | 2026-02-21, top-level properties with enough volume | [Search Analytics API reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) |

## What this means in practice

The interface shows the top 1,000 queries. On a site that gets clicks from more than 1,000 queries, the export cannot tell you how much of the gap between the chart total and the table is long tail cut by the row limit, and how much is anonymized. Pulling the same period through the API, one day at a time, recovers the long tail up to 50,000 rows a day. The text of anonymized queries is never shown anywhere; the BigQuery export at least counts them as separate rows, and the interface export lets you measure how much they weigh.

That measurement is what [`gsc-coverage`](README.md) does with the export you already have.
