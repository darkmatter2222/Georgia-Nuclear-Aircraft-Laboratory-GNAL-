# Georgia Nuclear Aircraft Laboratory

**Dawson Forest, Georgia · A living historical and environmental research archive**

What was built here, how did its use change, and what can the surviving
records actually establish? This project follows those questions through
technical reports, historical maps, photographs, archival collections and
documented field observations.

[Browse the public archive](https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/) · [Directory](https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/directory/) · [XML sitemap](https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/sitemap.xml)

Open [index.html](index.html) locally after cloning to explore the archive.
The hub runs offline and links back to original sources. Keep the images
directory alongside it. GitHub's file viewer displays the HTML source.

## Contribute to the archive

[Share information or a document](https://github.com/darkmatter2222/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/issues/new?template=contribute.yml)
or [suggest a correction](https://github.com/darkmatter2222/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/issues/new?template=correction.yml).
GitHub issues, usernames and uploads are public. Redact private details
before attaching files. We review open submissions during research rounds.

[Explore the evidence map](https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/#map).
Select a source to find other records citing it. Dotted links show context.
The landscape header is an AI illustration. The 2015 hot-cell photograph
is by [Thomson200, CC0](https://commons.wikimedia.org/wiki/File:Abandoned_GNAL_bulding,_Dawson_Forest.JPG).
Historical collection links open the original archives.

## Start with OpenCode

Use Python 3.10+, Git with push access to origin/main and an OpenCode session
with working web search, URL retrieval, file editing and shell permissions.
Use a dedicated clean checkout. Keep your existing provider and model settings.

```sh
git clone https://github.com/darkmatter2222/Georgia-Nuclear-Aircraft-Laboratory-GNAL-.git
cd Georgia-Nuclear-Aircraft-Laboratory-GNAL-
python tools/gnal.py queue
opencode-all.bat
```

Use your master GO prompt from the repository root. [goal.md](goal.md) sets
the objective and [AGENTS.md](AGENTS.md) defines a lap. For one lap, type
`/gnal` in OpenCode. The fleet launcher above is optional. Standard `opencode`
works with a configured model and [web search](https://opencode.ai/docs/tools/).

### Continuous operation

If your GO controller already repeats, let it own the loop. Otherwise try
`python tools/loop.py --once` and then `python tools/loop.py` for continuous
operation. The supervisor calls `opencode run` once per lap with a five-minute
pause between successful laps. Use `--delay 600` to change the pause or
`--launcher opencode-all.bat` for a wrapper that forwards run arguments.
Use Ctrl+C to stop. Run one controller per checkout. Multiple independent checkouts can share main. The supervisor stops on a failed
command, missing commit, unverified deployment or exhausted queue. It does not
install a background service, grant permissions or supply search credentials.

## Research priorities

[Seven starting questions](data/questions.json) cover the facility inventory,
reactor count, possible cesium-related reuse, possible incidents, disclosure
history, survey comparability and photographic evidence. Each is a lead.
An incident and intentional concealment require separate evidence.
Owner-reported map contributions remain unverified until sourced.

## How to audit a finding

Open **Evidence & assessment** to find the original document, locator and
interpretation. Follow its lap and search number into **Log** to see the
query and outcome. **Sources** links back to the findings that cite each
document. **Findings** retains superseded versions and relationships.
Filter Places by confirmed to isolate corroborated coordinates.

| Path | Purpose |
| --- | --- |
| [FORMAT.md](FORMAT.md) | JSON examples, evidence standards and units |
| data/laps/ | Append-only numbered research history |
| images/ | Rights-cleared local photographs and drawings |
| tools/gnal.py | Queue, validation, rendering and Git publication |
| tools/hub.html | Template for the generated index |
| tests/ | Synthetic offline tests, including a temporary Git remote |

## Maintenance

```sh
python tools/gnal.py start
# Research and add the next JSON lap and any permitted images.
python tools/gnal.py check
python tools/gnal.py build
# Review the generated hub and new files before publishing.
python tools/gnal.py ship
```

`ship` (also `publish`) fetches current main into an isolated build, assigns
the next available number, generates and audits the site, commits only the lap,
its new images and the hub, then pushes normally. It retries up to four total
attempts if main advances. After the push it fast-forwards the original checkout
and verifies GitHub Actions plus the live revision, homepage, sitemap and journal.
Use a full clone and one writer per checkout. GitHub CLI authentication is
recommended for API limits and required for CLI reruns.

Run `python tools/gnal.py verify` to resume deployment checks without pushing.
The pending receipt and draft backup stay under ignored .scratch/. A failed
check blocks new laps. Follow [AGENTS.md](AGENTS.md) for conflict resolution
and deployment repairs. Use `retry` only for a legacy pending local commit.
Never force push. Run the offline suite with
`python -m unittest discover -s tests`.

Validation checks structure and evidence counts. Historical interpretation,
source independence, reproduction rights and measurement quality still need
review. This archive provides no site access or radiation safety guidance.

## Public website

The Pages workflow rebuilds the interactive index and generates static HTML
on changes to main affecting data, tools, images, the index or the workflow.
Records use their ID within their collection. Source pages show citing
findings. The journal preserves search attempts. Only eligible canonical
pages appear in sitemap.xml. See FORMAT.md for publication choices.
Source pages qualify when cited by an eligible finding. A sitemap helps
discovery but cannot guarantee indexing.

In a separate clean checkout with no _site directory, run:

```sh
python tools/gnal.py build
python tools/publish_site.py
python tools/check_site.py
```

The checker follows rendered links from the homepage and compares canonical
URLs and robots metadata with the sitemap. Only _site is deployed. Links use
the production project URL in tools/publish_site.py. Update BASE if moving
the site. Keep generated artifacts out of the research checkout.

The hub embeds tools/hub.css and tools/hub.js at build time. The Pages workflow
uses Playwright and Chrome to test desktop and mobile navigation before upload.
For an optional local check, install Playwright in a virtual environment and run
`python tools/check_browser.py` after building _site. Set CHROME_BIN if needed.
The ordinary research commands require only the Python standard library and Git.

## Fact or fiction

[Search the GNAL FAQ](https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/faq/).
Filter by topic or verdict, or search the answers, dates, aliases, document
titles, publishers and evidence notes. Share the filtered URL or link to a
single permanent answer. The full list and detail pages work without scripts.

The baseline lives in data/faq.json. Append additions or revisions via the
next lap as described in FORMAT.md. Run `python tools/faq.py hot cell`
to find existing questions before drafting. Research runs through the
existing GO controller or tools/loop.py. While it is running with web search
available, each new ship requires a discussion search in the lap. GitHub
Pages builds and verifies the submitted evidence. It does not run a crawler.

FAQ cards show the yes/no answer and plain-language explanation. Expand
Scientific explanation for the technical basis. Individual pages show both
by default. Numbered references open original sources. The evidence section
lists the corresponding locators. Earlier editorial corrections are applied
from data/faq-revisions.json at their original lap boundary. Future changes
use the next lap's faq array and the current revision from tools/faq.py.

### Last updated

Every deployed HTML page shows its last content change in Eastern time.
The sitemap uses the same instant in UTC for each indexed URL. The first
timestamped deployment establishes the baseline for existing pages. Later
deployments compare the generated page (excluding inline styles and the
timestamp itself) with the previous public page-dates.json manifest. The
timestamp comes from the publishing commit when content changes. A search
filter or another site's changes cannot alter it. Offline preview builds
use local build time and do not request the public manifest.
