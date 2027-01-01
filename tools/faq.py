"""One versioned answer per intent. New revisions travel in the research lap."""
from collections import defaultdict
from difflib import SequenceMatcher
from html import escape
import json
from pathlib import Path
import re
import unicodedata

VERDICTS = ['Confirmed', 'Documented', 'Reported', 'Disputed', 'Unverified', 'Unresolved', 'Refuted']
CHANNELS = ['local news and reader questions', 'public forums and Reddit',
            'historical societies and oral histories', 'video discussions and local blogs']
NAMES = ['"Dawson Forest" nuclear', '"Georgia Nuclear Aircraft Laboratory"',
         '"Air Force Plant 67"', '"Dawsonville" Lockheed reactor', '"GNAL" Georgia']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def normalize(text):
    text = unicodedata.normalize('NFKD', text.casefold())
    text = text.replace('georgia nuclear aircraft laboratory', 'gnal')
    return ' '.join(re.findall(r'[a-z0-9]+', text))


def signature(text):
    return set(normalize(text).split()) - set('the a an did does do is was were at of in to for and really actually'.split())


def validate_scan(lap):
    i = lap.get('communitySearch')
    require(type(i) is int and 2 <= i <= len(lap['searches']),
            'communitySearch must point to a real public discussion search after the first query')
    require(lap['searches'][i-1]['outcome'].strip(), 'Describe public questions or a negative result')


def collect(laps, rows):
    seed = Path('data/faq.json')
    entries = json.loads(seed.read_text(encoding='utf8')) if seed.exists() else []
    # Apply editorial revisions at the original lap boundary, preserving history.
    revisions = Path('data/faq-revisions.json')
    updates = json.loads(revisions.read_text(encoding='utf8')) if revisions.exists() else {}
    questions = {}
    seen = {}
    signatures = []
    for lap in laps:
        if 'communitySearch' in lap:
            validate_scan(lap)
        require(isinstance(lap.get('faq', []), list), 'Expected faq array')
        entries.extend(lap.get('faq', []))
        entries.extend(updates.get(str(lap.get('number')), []))
    for q in entries:
        require(isinstance(q, dict) and all(isinstance(q.get(k), str) and q[k].strip()
                for k in ('id', 'question', 'answer', 'topic', 'verdict')), 'Incomplete FAQ')
        key = q['id']
        require(re.fullmatch('[a-z][a-z0-9-]{1,79}', key) and q['question'].endswith('?'),
                'Use a stable FAQ slug and a question ending in ?')
        old = questions.get(key)
        require(type(q.get('revision', 1)) is int and q.get('revision', 1) ==
                (old.get('revision', 1)+1 if old else 1), 'Stale or duplicate FAQ '+key)
        refs = q.get('records')
        require(isinstance(refs, list) and refs and all(isinstance(k,str) and k in rows for k in refs)
                and len(set(refs)) == len(refs), 'Missing or duplicate FAQ evidence '+key)
        require(q['verdict'] in VERDICTS, 'Unknown verdict '+key)
        if q['verdict'] == 'Disputed':
            require(len({a['source'] for k in refs for a in rows[k]['evidence']}) >= 2,
                    'Show both sources for '+key)
        aliases = q.get('aliases', [])
        require(isinstance(aliases, list), 'Use an aliases array')
        for title in [q['question'], *aliases]:
            require(isinstance(title,str) and normalize(title), 'Empty FAQ alias')
            label = normalize(title)
            words = signature(title)
            require(seen.setdefault(label, key) == key, 'Duplicate FAQ wording '+label)
            for other, phrase, tokens in signatures:
                if other == key:
                    continue
                similar = words and (words == tokens or len(words & tokens)/len(words | tokens) >= .88)
                if similar or (abs(len(label)-len(phrase)) < 8 and
                               SequenceMatcher(None, phrase, label).ratio() >= .94):
                    raise ValueError(f'Overlapping FAQs {key} and {other}. Merge or distinguish intent.')
            signatures.append((key, label, words))
        questions[key] = q
    answers = set()
    for key,q in questions.items():
        require(all('replacedBy' not in rows[k] for k in q['records']), 'Revise stale FAQ '+key)
        require(re.match(r'^(?:Is|Are|Was|Were|Do|Does|Did|Has|Have|Had|Can|Could|Will|Would|Should|May|Might) ', q['question'], re.I),
                'Ask one yes/no question for '+key)
        require(re.fullmatch(r'(Yes|No)\. \S.{18,}', q['answer'], re.S),
                'Start with Yes. or No. and explain in plain language for '+key)
        tech = q.get('technical')
        require(isinstance(tech,str) and len(tech.strip()) >= 40
                and not re.match(r'^(yes|no)[.,!]', tech.strip(), re.I)
                and normalize(tech) != normalize(q['answer'].split(' ',1)[1]),
                'Provide a distinct technical explanation without a second verdict for '+key)
        answer = normalize(q['answer'])
        require(answer and answer not in answers, 'Duplicate answer '+key)
        answers.add(answer)
    return questions


def prompt(laps):
    n = len(laps)
    print('FAQ discovery:', NAMES[n % len(NAMES)], '·', CHANNELS[n % len(CHANNELS)],
          '· use a fresh angle. Log communitySearch and check python tools/faq.py before adding.')
    for lap in laps[-3:]:
        if 'communitySearch' in lap:
            print('Recent discussion:', lap['searches'][lap['communitySearch']-1]['outcome'])


def render(questions, rows, sources, link, record, source, listing, emit, timeline=()):
    e = escape
    milestones = defaultdict(list)
    for entry in timeline:
        milestones[entry['record']].append(entry)
    cards = []
    reverse = defaultdict(list)
    for key,q in questions.items():
        for ref in q['records']:
            reverse[ref].append(key)

    def question(key):
        return link('faq/'+key+'/', questions[key]['question'])

    for key,q in questions.items():
        emit('faq/'+key+'/')
        parts = []
        dates = []
        references = {}
        terms = list(q.get('aliases', []))
        related = set()
        for ref in q['records']:
            r = rows[ref]
            terms.extend([r['title'],r['date'],ref,r['detail']])
            related.update(reverse[ref])
            citations = []
            for a in r['evidence']:
                s = sources[a['source']]
                number = references.setdefault(a['source'], len(references)+1)
                terms.extend([s['title'], s['publisher'], a['locator'], a['note']])
                citations.append(f'<small>[{number}] {e(a["stance"])} the linked finding · {e(a["locator"])}</small>'
                    + f'<a href="{e(s["url"])}">{e(s["title"])} ↗</a><p>{e(a["note"])}</p>'
                    + link('sources/'+s['id']+'/', 'Source record'))
            parts.append('<h3>'+record(ref)+'</h3><p>'+e(r['rationale'])+'</p>'+listing(citations))
            for point in milestones[ref]:
                dates.append((point['date'], ref, point['title']))
                terms.extend([point['date'], point['title']])
        refs = '<span class="refs">' + ' '.join(
            f'<a href="{e(sources[sid]["url"])}" title="{e(sources[sid]["title"])}" '
            f'aria-label="Source {n} — {e(sources[sid]["title"])}">[{n}]</a>'
            for sid,n in references.items()) + '</span>'
        decision, plain = q['answer'].split(' ',1)
        short = f'<p class="answer"><strong>{decision}</strong> {e(plain)} {refs}</p>'
        science = '<p class="technical">'+e(q['technical'])+' '+refs+'</p>'
        body = '<small>'+e(q['topic'])+' / '+e(q['verdict'])+'</small>'
        body += '<h2>In plain language</h2>'+short+'<h2>Scientific explanation</h2>'+science
        terms.append(q['technical'])
        body += '<h2>Timeline</h2>'
        if dates:
            body += listing(e(d)+' · '+e(title)+'<br>'+record(k) for d,k,title in sorted(dates))
        else:
            body += '<p>No dated milestone has been linked to this answer yet.</p>'
        body += link('timeline/', 'Explore the full GNAL timeline →')
        body += '<h2>'+('Where sources disagree' if q['verdict']=='Disputed' else 'What the sources say')+'</h2>'
        body += ''.join(parts)
        related.discard(key)
        others = sorted(related)+[k for k,v in questions.items() if k!=key and k not in related and v['topic']==q['topic']]
        if others:
            body += '<h2>Related questions</h2>'+listing(question(k) for k in others[:5])
        body += '<p>'+link('faq/','Search all questions →')+'</p>'
        emit(None,q['question'],q['answer'],body)
        emit('faq/')
        cards.append(f'<li data-topic="{e(q["topic"])}" data-verdict="{e(q["verdict"])}" '
            + f'data-terms="{e(" ".join(terms))}"><small>{e(q["topic"])} · {e(q["verdict"])}</small>'
            + question(key)+short+'<details><summary>Scientific explanation</summary>'
            + science+'</details></li>')
    emit('faq/')
    controls = '<label>Search questions, answers and sources<input id="query" type="search" placeholder="Try hot cell, 80 watts or cobalt-60"></label>'
    for field in ('topic','verdict'):
        controls += f'<select aria-label="{field}" id="{field}"><option value="">All {field}s</option>'
        controls += ''.join('<option>'+e(v)+'</option>' for v in sorted({q[field] for q in questions.values()}))+'</select>'
    body = '<p>Trace Dawson Forest stories back to the documents. Open a question for the evidence, dates and competing accounts.</p>'
    body += '<div class="finder" hidden>'+controls+'<output aria-live="polite"></output></div>'
    body += '<ul id="answers">'+''.join(cards)+'</ul><script>'+Path('tools/faq.js').read_text(encoding='utf8')+'</script>'
    emit(None, 'Fact or fiction? GNAL questions and answers',
         'Search Dawson Forest questions by topic, evidence, document or date.',body)


if __name__ == '__main__':
    import gnal
    import sys
    data,_ = gnal.archive()
    rows = {r['id']:r for lap in data['laps'] for r in lap['records']}
    words = signature(' '.join(sys.argv[1:]))
    faq = collect(data['laps'], rows)
    for q in sorted(faq.values(),key=lambda q:-len(words & signature(q['question']+' '+q['answer']+' '+q['technical']))):
        print(q['id'],q.get('revision',1),q['question'])
