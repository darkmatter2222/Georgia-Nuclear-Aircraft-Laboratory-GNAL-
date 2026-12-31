# Georgia Nuclear Aircraft Laboratory

**Dawson Forest, Georgia · A living historical and environmental research archive**

What was built here, how did its use change, and what can the surviving
records actually establish? This project follows those questions through
technical reports, historical maps, photographs, archival collections and
documented field observations.

Open [index.html](index.html) locally after cloning to explore the archive.
The hub runs offline and links back to original sources. Keep the images
directory alongside it. GitHub's file viewer displays the HTML source.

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
Use Ctrl+C to stop. Only run one controller. The supervisor stops on a failed
command, missing commit, unverified push or exhausted queue. It does not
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
python tools/gnal.py publish
```

Publish rebuilds the hub, checks the file set, commits and pushes to main,
then verifies the remote SHA. After an interrupted push inspect git status
and run `python tools/gnal.py retry` for a clean pending lap. Resolve any
divergence before resuming. Never force push. Run the offline suite with
`python -m unittest discover -s tests`.

Validation checks structure and evidence counts. Historical interpretation,
source independence, reproduction rights and measurement quality still need
review. This archive provides no site access or radiation safety guidance.
