# Archive format · v1

The unit of publication is one UTF-8 JSON object in `data/laps/NNNNNN.json`.
Use the number from `start`. IDs are globally unique lowercase slugs starting
with a letter, 2–80 characters, digits and hyphens allowed. References may
point to earlier laps. No record is silently overwritten.

## Minimal example

This is an illustrative negative lap. Replace every placeholder with real
research. Never publish example data. The first query must match the lead.
Search numbers are one-based positions in the searches array.

```json
{
  "date": "2000-01-01",
  "lead": "site",
  "summary": "Describe the gap and what changed.",
  "communitySearch": 2,
  "searches": [
    {"query": "\"Georgia Nuclear Aircraft Laboratory\" site:osti.gov facilities site plan", "outcome": "Actual outcome"},
    {"query": "Public discussion search", "outcome": "Provider, public question and URL or negative result"},
    {"query": "Alternative explanation", "outcome": "Actual outcome"}
  ],
  "sources": [],
  "records": [],
  "next": [
    {"id": "map-revision", "question": "Which revision is this?", "basis": "gap", "query": "Precise unused query", "test": "Compare revision blocks against dated inventories."}
  ]
}
```

Use the retrieval date for the lap. Include the search provider in outcomes.
Add 0–3 follow-ups. Each inherits its parent topic. Use a record or source ID
as basis whenever possible. For a gap explain the missing evidence in summary.
The scheduler favors topics with fewer completed laps, then older leads.
Search query comparisons ignore case and repeated whitespace.

## Source and finding examples

These synthetic objects illustrate the two arrays. Reuse existing source IDs.
Capture canonical public URLs without session tokens. Keep stable report numbers,
accessions and original authors in title or publisher. Use published = unknown
when undated. A family identifies the underlying origin of the information,
including derivative accounts and mirrored copies. Assign it conservatively.

```json
{
  "sources": [
    {"id":"src-example","search":1,"title":"Example inventory, revision A","url":"https://example.org/inventory","publisher":"Example archive","published":"unknown","family":"inventory-a","type":"primary inventory"}
  ],
  "records": [
    {
      "id":"evt-example","kind":"event","title":"Example construction milestone",
      "date":"1958","detail":"One atomic assertion.","status":"tentative",
      "rationale":"Only one inventory has been inspected.",
      "evidence":[{"source":"src-example","locator":"p. 4, row 2","stance":"supports","note":"Paraphrase exactly what is documented."}],
      "links":[]
    }
  ]
}
```

Use YYYY, YYYY-MM, YYYY-MM-DD or unknown for the historical date.
Preserve ranges and approximate dates in detail. Never invent a day. Record
each construction, commissioning, reuse and closure milestone separately.
Use a page, plate, timestamp, dataset row or section heading for locator.

| Status | Minimum evidence |
| --- | --- |
| tentative | One supporting family |
| confirmed | Two independent supporting families |
| disputed | Evidence both for and against |
| refuted | Two independent contradicting families |

Stances are supports and contradicts. Counts are minimums. Verify independence
manually. Require direct, high-quality documentation before confirmation and
explain any contrary evidence. Leave unresolved conflicts disputed. Corrections
use supersedes with the earlier ID and a fresh assessment of all evidence.
Findings preserves prior versions. Other collection views show current versions.

## Publication and discoverability

For new records, set the optional field `publication` deliberately.

- `"article"` identifies a distinct, useful, sourced finding. A tentative
  finding can qualify if it clearly explains the limits of the evidence.
- `"journal"` keeps a record accessible with noindex. Use for supporting
  research notes that warrant a record but lack standalone historical value.
- Omitted or `"auto"` preserves compatibility. Current non-claim records,
  confirmed, disputed and refuted claims, and selected legacy claims qualify.
  Superseded versions always remain accessible with noindex.

Write a specific title using the subject, action and supported date or
location. Lead detail with the finding in plain language. Expand unfamiliar
abbreviations on first use. Avoid repetitive keywords, vague pronouns and
lap IDs in titles. Give the precise evidence locator and explain conflicting
accounts. Use links only for meaningful relationships. IDs form permanent
URLs. Keep existing IDs intact and use supersedes for corrections.

A failed request or unsuccessful query belongs in searches[].outcome and
summary. Do not create a finding solely to fill the records array. A source
mentioning a facility cannot establish that another archive lacks records.

## Record extensions

- **event, claim, organization, person, artifact** use the common fields above.
  Use links like `[{"relation":"documented-by","target":"doc-id"}]` to earlier
  records for graph edges. Include roles and aliases in detail.
- **place** requires numeric lon (X), lat (Y) in WGS84 decimal degrees, positive
  accuracy_m and method describing datum, georeferencing and error estimate.
  Keep original grid coordinates and map revision in detail. Confirm the
  position itself independently. Keep unlocated buildings as claims.
- **reading** requires numeric value, unit, instrument, uncertainty and context
  as text except for value. Give date, original time zone, calibration status,
  duration, height, background and dataset row where available. Mark unknowns
  explicitly. Optional GPS needs the same four fields as place. Preserve raw
  units. Never substitute count rate for dose rate. Use individual records
  for measurements and cite their original dataset. Suppress private endpoints.
- **photo** requires credit and rights. Omit image for link-only citations.
  For reusable material use image like `images/plate-01.jpg` with lowercase
  slug and jpg, jpeg, png or webp extension. Include license and permission
  evidence in rights. Use a browser-friendly copy with metadata removed.

## Timeline view

The Timeline in `index.html` is a derived view generated by
`python tools/gnal.py build` from `tools/hub.html`. Do not maintain it by
hand. Build from research records and check the generated result.

- Events, dated readings and dated photographs appear automatically. For
  another substantive dated record, add a field such as `"timeline": "Documents"`
  in the new lap. Categories are `Operations`, `Field studies`, `Photographs`
  and `Documents`. An event defaults to Operations. Use Documents for the
  publication or release itself. Use the actual capture date for photos.
- Give only supported precision (YYYY, YYYY-MM or YYYY-MM-DD). Avoid January
  1 placeholders, search dates, negative searches and presumed closure dates.
  Use separate records for distinct dated milestones. Do not repeat a milestone
  just because a second source mentions it. Check date, subject and source.
- Historical selections in data/timeline.json link earlier records to reviewed
  dates and summaries, including dates stated inside a later document. Leave
  this file alone during ordinary laps. Superseded records drop out. If a
  correction replaces a dated claim, mark its replacement for the timeline
  where supported. Only events may appear under Undated.
- Prefer `event` for dated milestones — construction, commissioning, reuse,
  incidents and closure — so they appear in the Timeline. Use `claim` for
  undated assertions and interpretations.
- Every `event` needs at least one `supports` citation. Each Timeline entry
  links its title to the first supporting source and lists every evidence
  citation as a link to its original document with its locator, alongside
  the record's status.
- After adding or correcting an event, rebuild and check the Timeline: the
  entry appears once, in date order, with working source links.

The generated index embeds the complete JSON history, questions and queue.
Derived lap fields number, topic and question, and record field replacedBy,
are reserved for the builder.

## Concurrent publication

Use the filename printed by `start` for the local draft. The final lap number
is assigned against current origin/main by `python tools/gnal.py ship`.
Use stable record and source IDs in references. Avoid hardcoded future journal
URLs. Check the published number and live link after deployment. Follow
AGENTS.md for evidence conflicts and repairs.

## How findings appear in the interface

Each event needs a date or `unknown`, a short factual title and a supporting
citation. The first supporting citation is the timeline title link. Each
evidence entry generates a map edge showing support or contradiction.
Use `links` with a stable target ID and a specific relation only when the
relationship is documented. Corrections use `supersedes`. The map also
derives dotted contextual links from shared sources and shared logs.
Never create a relationship just to fill space on the map. Photographs
need provenance, credit and rights. Keep externally restricted images as
catalog links. Respect requests to omit usernames from public descriptions.

## FAQ changes in a new lap

communitySearch is the one-based index of the public discussion query,
after the reserved first search. New ships require it. Historical files
stay unchanged. Use an optional faq array in the same JSON object.

```json
{"faq":[{"id":"example-intent","revision":1,"topic":"Reactors",
"question":"Does the inventory establish that the facility opened?",
"answer":"No. The inventory lists a plan but gives no opening date.",
"technical":"The entry is in the planned facilities table. A commissioning record would be needed to establish that operations began.",
"verdict":"Reported","records":["example-record-id"],
"aliases":["What did the inventory document?"]}]}
```

Each question must ask one yes/no proposition. The answer field starts
with exactly "Yes. " or "No. " and then gives a brief explanation in everyday
words. The technical field is required and explains the measurements, units,
method, precision and uncertainty or the dated documentary evidence and its
limitations. Do not repeat the verdict. Both explanations must be supported
by the cited records. The generator numbers and links those sources in both.
For uncertain evidence ask whether the records establish the claim. Do not
convert absence of evidence into a categorical denial of the event.

Never ship placeholders. Use current record IDs, including dated events
where applicable, instead of bare URLs. Cite inspected documents through
each record's evidence with stance, locator and note. Each answer needs
its own supporting evidence. Source stances apply to the underlying
finding. A disputed answer needs at least two sources and must explain
the disagreement in the answer itself.

Choose Confirmed for corroborated conclusions, Documented for a specific
documented fact, Reported for attributed accounts, Disputed for competing
accounts, Unverified for unsupported assertions, Unresolved for open
questions with useful evidence, or Refuted for direct counterevidence.
Missing evidence alone cannot refute a claim.

For an update supply the complete entry with the same id and the next
revision number. Default revision is 1. Preserve prior aliases and add
the old question as an alias if rewording. Aliases are searchable and
never get separate pages. Run python tools/faq.py to see current revisions.
The generator uses only the latest revision. One stable canonical URL per
question is linked from /faq/ and included in sitemap.xml.
