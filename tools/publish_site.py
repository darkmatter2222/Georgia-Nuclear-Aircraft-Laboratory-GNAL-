"""Build the GNAL Pages artifact in a fresh _site directory."""
from collections import defaultdict
from html import escape
from pathlib import Path
import os
import re
import shutil
import xml.etree.ElementTree as ET

import gnal
import faq
import page_dates
import json
from datetime import datetime, timezone

BASE = 'https://darkmatter2222.github.io/Georgia-Nuclear-Aircraft-Laboratory-GNAL-/'
OUT = Path('_site')
GROUPS = {'event': 'timeline', 'claim': 'findings', 'reading': 'readings',
          'photo': 'photographs', 'place': 'places', 'organization': 'organizations',
          'person': 'people', 'artifact': 'artifacts'}
TOPICS = {'site': 'Facilities and site history', 'incident': 'Incidents',
          'reactors': 'Reactors', 'disclosure': 'Public disclosure',
          'survey': 'Environmental surveys', 'archive': 'Maps and photographs',
          'cesium': 'Cesium research'}
STYLE = """
.finder:not([hidden]){display:flex;gap:10px;flex-wrap:wrap;align-items:end;background:#e4eade;padding:20px;border-top:4px solid #be873c}
.finder label{flex:1 1 100%;font-weight:600}.finder input,.finder select{font:inherit;padding:10px;border:1px solid #8caa9b;border-radius:5px;color:#193c36;background:white;width:100%;max-width:100%}
.finder select{flex:1 1 180px}.finder output{flex:1 1 100%}
.refs a{font:600 .86rem system-ui;padding:3px;white-space:nowrap}
.answer strong{color:#125748}summary{cursor:pointer;font-weight:600;color:#19594d}
#answers .answer{font:inherit}#answers details{border-top:1px solid #d5ded6;padding-top:10px}
#answers li>a,.answer{font:normal 1.35rem/1.45 Georgia}#answers li{padding:22px;margin:16px 0}
#answers small{margin-bottom:8px}#answers [data-verdict=Disputed]{border-color:#b85216}
*{box-sizing:border-box}body{margin:0;background:#f4f3ec;color:#193c36;
font:17px/1.65 system-ui;overflow-wrap:anywhere}header{background:#123b34;
border-top:5px solid #e7ae52}header a{color:#fffefa}
header{background:#0d302e;border-top:0;border-bottom:3px solid #ebba71}
header>div{font-size:15px;font-weight:600}header a,footer a{text-underline-offset:4px}
main{padding-top:44px}h1{letter-spacing:-.03em}h2{margin-top:38px}
li{border:1px solid #d3dbce;border-radius:6px}footer{border-top:1px solid #ccd2c6;font-size:15px}header div,main,footer{
max-width:880px;margin:auto;padding:24px 5%}header div,small{font:600 14px/1.6 monospace}
h1,h2{font:normal clamp(30px,5vw,48px)/1.14 Georgia;margin:24px 0 16px}
h2{font-size:27px}a{color:#19594d;text-underline-offset:3px}a:hover{color:#b85216}
ul{padding:0;list-style:none}li{background:#fffefa;border-left:4px solid #8caa9b;
margin:10px 0;padding:14px 18px}li small{display:block;color:#48645d}
img{max-width:100%}footer{border-top:1px solid #becac0;font-size:14px}
"""


def e(value):
    return escape(str(value))


def listing(items):
    return '<ul>' + ''.join('<li>' + x + '</li>' for x in items) + '</ul>'


# Earlier records have no publication field. Preserve immutable research laps.
LEGACY_ARTICLES = set("""
claim-lac147-inventory-1960 claim-rer-ii-planned-only claim-hot-cell-building
claim-nsf-admin-lab claim-sdf-reactor-not-installed claim-cerf-rer-configurations-1958
claim-lac-critical-facility-1959 claim-gnal-soil-co60-eu152-only
claim-lockheed-reported-aec-1967 claim-dnr-2000-2002-under-10
claim-nara-film-1959 claim-lac147-1958-hazards claim-iaea-570-008kw
claim-july-1-1967-date-invention claim-phillips-method-outline
claim-building-4475-is-msfc claim-80w-moved-georgia-tech-savannah
claim-gatech-reactor-separate claim-drum-leak-date-unknown
claim-phillips-recipients-1991 claim-emory-accession-found
""".split())


def substantive(row):
    if 'replacedBy' in row or row.get('publication') == 'journal':
        return False
    if row.get('publication') == 'article' or row['id'] in LEGACY_ARTICLES:
        return True
    # Conservative default for historical claims written before publication labels.
    return row['kind'] != 'claim' or row['status'] in ('confirmed', 'disputed', 'refuted')


def build(previous=None, now=None):
    data, assets = gnal.archive()
    if OUT.exists():
        raise ValueError('Build in a clean checkout or move _site first')
    OUT.mkdir()
    for asset in assets | {'images/dawson-illustration.webp', 'images/hot-cell-2015.webp'}:
        dest = OUT / asset
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(asset, dest)
    laps = data['laps']
    topics = {q['id']: q['question'] for q in data['questions']}
    rows, sources, origin = {}, {}, {}
    citations, related = defaultdict(list), defaultdict(list)
    for lap in laps:
        for src in lap['sources']:
            sources[src['id']] = src
        for row in lap['records']:
            key = row['id']
            if row.get('publication', 'auto') not in ('auto', 'journal', 'article'):
                raise ValueError('Unknown publication label for ' + key)
            rows[key], origin[key] = row, lap
            for entry in row['evidence']:
                citations[entry['source']].append((key, entry))
            for link in row.get('links', []):
                related[link['target']].append(key)

    pages, indexed = {}, set()
    edges = defaultdict(set)
    current = ''

    def link(path, label):
        edges[current].add(path)
        return f'<a href="{BASE}{path}">{e(label)}</a>'

    def record(key):
        row = rows[key]
        return link(GROUPS[row['kind']] + '/' + key + '/', row['title'])

    def item(key):
        row = rows[key]
        status = 'superseded' if 'replacedBy' in row else row['status']
        return f'<small>{e(row["date"])} · {e(status)}</small>' + record(key)

    def topic(key):
        return link('topics/' + key + '/', TOPICS.get(key, topics[key]))

    def journal(lap):
        return link('journal/%06d/' % lap['number'], 'Research log %06d' % lap['number'])

    def source(key):
        return link('sources/' + key + '/', sources[key]['title'])

    def external(src):
        return f'<a href="{e(src["url"])}">{e(src["title"])}</a>'

    def page(title, description, body, include=True):
        path = current
        if path in pages:
            raise ValueError('Duplicate page ' + path)
        if include:
            indexed.add(path)
        else:
            body = '<small>Research archive</small>' + body
        robots = '' if include else '<meta name="robots" content="noindex">'
        nav = link('', 'GNAL · Dawson Forest') + ' / ' + link('directory/', 'Directory')
        if not path.startswith('faq/'):
            nav += ' / ' + link('faq/', 'Fact or fiction?')
        group = path.split('/')[0] + '/'
        if group != path:
            nav += ' / ' + link(group, group[:-1].title())
        title = e(title)
        desc = e(' '.join(description.split())[:240])
        pages[path] = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | GNAL · Dawson Forest</title>
<meta name="description" content="{desc}">{robots}
<link rel="canonical" href="{BASE}{path}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{BASE}{path}"><style>{STYLE}</style></head>
<body><header><div>{nav}</div></header><main><h1>{title}</h1>{body}</main>
<footer><a href="{BASE}#contribute">Share information or suggest a correction ↗</a>
<p>Georgia Nuclear Aircraft Laboratory · Dawson Forest, Georgia.
Historical evidence and field readings do not establish current site safety.</p></footer></body></html>"""

    questions = faq.collect(laps, rows)
    def emit(path, *args):
        nonlocal current
        if path is not None:
            current = path
        else:
            page(*args)

    faq.render(questions, rows, sources, link, record, source, listing, emit, data['timeline'])
    groups = defaultdict(list)
    by_topic = defaultdict(list)
    for key, row in rows.items():
        group = GROUPS[row['kind']]
        current = f'{group}/{key}/'
        if 'replacedBy' not in row:
            groups[group].append(key)
            if substantive(row):
                by_topic[origin[key]['topic']].append(key)
        lap = origin[key]
        body = f'<small>{e(row["date"])} · {e(row["status"])}</small>'
        for field, label in [('replacedBy', 'Superseded by'), ('supersedes', 'Corrects')]:
            if field in row:
                body += f'<p>{label} {record(row[field])}</p>'
        body += f'<p>{e(row["detail"])}</p>'
        if 'image' in row:
            body += f'<img src="{BASE}{e(row["image"])}" alt="{e(row["title"])}">'
        for name in ('credit', 'rights', 'value', 'unit', 'instrument', 'uncertainty',
                     'context', 'lat', 'lon', 'accuracy_m', 'method'):
            if name in row:
                body += f'<p><b>{name.replace("_"," ").title()}</b> {e(row[name])}</p>'
        body += f'<p><a href="{BASE}#map/{key}">Trace connections in the evidence map →</a></p>'
        body += '<h2>Evidence assessment</h2><p>' + e(row['rationale']) + '</p>'
        body += listing(f'<small>{e(a["stance"])} · {e(a["locator"])}</small>'
                        + external(sources[a['source']]) + '<p>' + e(a['note']) + '</p>'
                        + link('sources/' + a['source'] + '/', 'Source details')
                        for a in row['evidence'])
        links = [e(a['relation']) + ' · ' + record(a['target']) for a in row.get('links', [])]
        links.extend('Referenced by · ' + record(k) for k in dict.fromkeys(related[key]))
        if links:
            body += '<h2>Related research</h2>' + listing(links)
        body += '<p>' + topic(lap['topic']) + ' · ' + journal(lap) + '</p>'
        answers = [link('faq/'+q['id']+'/', q['question']) for q in questions.values() if key in q['records']]
        if answers:
            body += '<h2>Questions answered here</h2>' + listing(answers)
        page((row['status'].title() + ' · ' if row['status'] != 'confirmed' else '') + row['title'], row['status'].title() + ' — ' + row['detail'], body, substantive(row))

    if data['timeline']:
        groups.setdefault('timeline', [])
    for group, keys in groups.items():
        current = group + '/'
        if group == 'timeline':
            entries = []
            for entry in data['timeline']:
                k = entry['record']
                row = rows[k]
                citation = next(c for c in row['evidence'] if c['stance'] == 'supports')
                entries.append(f'<small>{e(entry["date"])} · {e(entry["category"])} · {e(row["status"])}</small>'
                               + link(GROUPS[row['kind']]+'/'+k+'/', entry['title'])
                               + '<p>'+e(entry['detail'])+'</p>'+external(sources[citation['source']])
                               + ' · '+e(citation['locator']))
            page('GNAL timeline', 'Reactor operations, photographs, monitoring and public records at Dawson Forest.',
                 f'<p><a href="{BASE}#timeline">Search and filter the interactive timeline →</a></p>'
                 + listing(entries))
            continue
        else:
            keys.sort(key=lambda k: not substantive(rows[k]))
        page(group.title(), f'{len(keys)} current GNAL records in {group}.',
             listing(item(k) for k in keys), any(substantive(rows[k]) for k in keys))

    for key, src in sources.items():
        current = 'sources/' + key + '/'
        body = f'<p>{e(src["publisher"])} · {e(src["published"])} · {e(src["type"])}</p>'
        body += '<p>Original document · ' + external(src) + '</p><h2>Cited in</h2>'
        body += listing(item(k) + '<p>' + e(a['locator']) + ' · ' + e(a['note']) + '</p>'
                        for k, a in citations[key])
        page(src['title'], src['publisher'] + ' — ' + src['title'], body,
             any(substantive(rows[k]) for k, _ in citations[key]))
    current = 'sources/'
    page('Sources', 'Documents and citations for the GNAL archive.',
         listing(source(k) for k in sorted(sources, key=lambda k: sources[k]['title'])))

    for key, question in topics.items():
        current = 'topics/' + key + '/'
        body = '<p>' + e(question) + '</p>' + listing(item(k) for k in by_topic[key])
        page(TOPICS.get(key, key.title()), question, body, bool(by_topic[key]))
    current = 'topics/'
    page('Research topics', 'Browse GNAL research by historical question.',
         listing(topic(k) + '<p>' + e(q) + '</p>' for k, q in topics.items()))

    for lap in laps:
        current = 'journal/%06d/' % lap['number']
        body = '<p>' + topic(lap['topic']) + ' · ' + e(lap['date']) + '</p>'
        body += '<p>' + e(lap['summary']) + '</p>'
        body += listing(item(r['id']) for r in lap['records'])
        body += listing(source(s['id']) for s in lap['sources'])
        body += '<h2>Search history</h2>' + listing(
            e(s['query']) + '<p>' + e(s['outcome']) + '</p>' for s in lap['searches'])
        page(lap['question'], lap['summary'], body, False)
    current = 'journal/'
    page('Research journal', 'Searches and research notes in reverse order.',
         listing(journal(l) + ' · ' + e(l['question']) for l in reversed(laps)), False)
    current = 'directory/'
    page('Archive directory', 'Explore the history of the Georgia Nuclear Aircraft Laboratory.',
         listing(link(g + '/', g.title()) for g in ['topics', *sorted(groups), 'sources', 'journal'])
         + '<h2>Research questions</h2>' + listing(topic(k) for k in topics))

    current = ''
    hub = Path('index.html').read_text(encoding='utf8')
    nav = ' &nbsp; · &nbsp; '.join(link(g + '/', g.title()) for g in
                                  ['directory', 'topics', *sorted(groups), 'sources', 'journal'])
    gnal.check('<main>' in hub and '<title>' in hub, 'Unexpected homepage template')
    meta = f'<link rel="canonical" href="{BASE}"><meta name="description" content="Explore the Georgia Nuclear Aircraft Laboratory in Dawson Forest through historical events, environmental surveys, photographs and original sources.">'
    pages[''] = hub.replace('<title>', meta + '<title>', 1).replace(
        '<!--DIRECTORY-->', '<div class="wrap directory">Archive directory · ' + nav + '</div>')
    feature = '<a class="gold" href="' + BASE + 'faq/">Fact or fiction? Search ' + str(len(questions)) + ' answers →</a>'
    pages[''] = pages[''].replace('<div class="actions">', '<div class="actions">'+feature, 1)
    edges[''].add('faq/')
    indexed.add('')

    seen, pending = set(), ['']
    while pending:
        path = pending.pop()
        if path not in pages:
            raise ValueError('Missing destination ' + path)
        if path not in seen:
            seen.add(path)
            pending.extend(edges[path])
    gnal.check(seen == set(pages), 'Unreachable pages')
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    history = {}
    now = now or datetime.now(timezone.utc)
    for path, html in pages.items():
        html, history[path] = page_dates.stamp(html, (previous or {}).get(path), now)
        dest = OUT / path / 'index.html'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html, encoding='utf8')
        if path in indexed:
            url = ET.SubElement(root, 'url')
            ET.SubElement(url, 'loc').text = BASE + path
            ET.SubElement(url, 'lastmod').text = history[path]['updated']
    (OUT/'page-dates.json').write_text(json.dumps(history), encoding='utf8')
    ET.ElementTree(root).write(OUT / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    print(f'{len(pages)} pages, {len(indexed)} sitemap entries')


if __name__ == '__main__':
    os.chdir(gnal.ROOT)
    if os.environ.get('PUBLISH_PAGES') == '1':
        build(page_dates.previous(BASE), datetime.fromisoformat(gnal.git('show','-s','--format=%cI','HEAD')))
    else:
        build()
