"""GNAL archive and publication commands. Python 3.10+, standard library."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
KINDS = {'event', 'place', 'reading', 'person', 'organization', 'artifact', 'photo', 'claim'}
STATUSES = {'tentative', 'confirmed', 'disputed', 'refuted'}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def require(row, fields):
    for key in fields.split():
        check(isinstance(row.get(key), str) and row[key].strip(), f'Missing text: {key}')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def normalized(s):
    return ' '.join(s.casefold().split())


def coordinates(row):
    for field, limit in [('lon', 180), ('lat', 90), ('accuracy_m', math.inf)]:
        n = row.get(field)
        check(type(n) in (int, float) and math.isfinite(n) and abs(n) <= limit, field)
    check(row['accuracy_m'] > 0, 'Give a positive position uncertainty')
    require(row, 'method')


def archive():
    seeds = read('data/questions.json')
    queue, sources, records, assets, history = {}, {}, {}, set(), []
    ids, queries, urls, used = {'stats'}, set(), set(), set()
    counts = {}

    def register(row):
        key = row['id']
        check(re.fullmatch('[a-z][a-z0-9-]{1,79}', key) and key not in ids, f'Invalid or reused ID {key}')
        ids.add(key)
        return key

    def enqueue(row, topic, born):
        require(row, 'question query test')
        q = normalized(row['query'])
        check(q not in used and q not in queries, f'Repeated query {q}')
        queries.add(q)
        queue[register(row)] = dict(row, topic=topic, born=born)

    for seed in seeds:
        counts[seed['id']] = 0
        enqueue(seed, seed['id'], 0)

    for i, file in enumerate(sorted(Path('data/laps').glob('*.json')), 1):
        check(file.name == f'{i:06}.json', f'Expected lap {i:06}')
        lap = read(file)
        require(lap, 'date lead summary')
        check(all(isinstance(lap[k], list) for k in ('searches','sources','records','next')),
              'Expected arrays for searches, sources, records, next')
        dt.date.fromisoformat(lap['date'])
        check(lap['lead'] in queue, f'{file}: lead already closed or unknown')
        lead = queue.pop(lap['lead'])
        topic = lead['topic']
        counts[topic] += 1
        check(3 <= len(lap['searches']) <= 6, 'Log 3–6 searches')
        for j, search in enumerate(lap['searches']):
            require(search, 'query outcome')
            q = normalized(search['query'])
            check(q not in used, f'Already searched: {q}')
            check(q == normalized(lead['query']) if j == 0 else q not in queries,
                  'Use the queued query first and reserve other queued searches')
            used.add(q)
        for source in lap['sources']:
            require(source, 'title url publisher published family type')
            url = source['url']
            u = urlsplit(url)
            check(u.scheme in ('http', 'https') and u.hostname and not u.username
                  and not re.search(r'[\s<>\\"]', url), 'Invalid source URL')
            key = u._replace(fragment='').geturl().rstrip('/')
            check(key not in urls, 'Reuse existing source')
            urls.add(key)
            check(type(source['search']) is int and 1 <= source['search'] <= len(lap['searches']),
                  'Bad search reference')
            sources[register(source)] = source
        for row in lap['records']:
            require(row, 'kind title detail status date rationale')
            check('replacedBy' not in row, 'Use supersedes on the new record')
            kind, status = row['kind'], row['status']
            check(kind in KINDS and status in STATUSES, 'Bad kind/status')
            date = row['date']
            if date != 'unknown':
                check(re.fullmatch(r'\d{4}(-\d\d(-\d\d)?)?', date), 'Bad date')
                dt.date.fromisoformat(date + {4:'-01-01', 7:'-01', 10:''}[len(date)])
            check(isinstance(row['evidence'], list) and row['evidence'], 'Missing evidence')
            families = {'supports': set(), 'contradicts': set()}
            for cite in row['evidence']:
                require(cite, 'source locator note stance')
                check(cite['stance'] in families, 'Bad stance')
                families[cite['stance']].add(normalized(sources[cite['source']]['family']))
            yes, no = (len(x) for x in families.values())
            check({'tentative': yes > 0, 'confirmed': yes >= 2, 'disputed': yes and no,
                   'refuted': no >= 2}[status], 'Insufficient independent evidence')
            if kind == 'event':
                check(families['supports'], 'Timeline events need a supporting source')
            for link in row.get('links', []):
                require(link, 'relation target')
                check(link['target'] in records, 'Unknown link')
            if 'supersedes' in row:
                old = records[row['supersedes']]
                check(old['kind'] == kind and 'replacedBy' not in old, 'Invalid correction')
                old['replacedBy'] = row['id']
            if kind == 'place' or any(k in row for k in ('lat','lon','accuracy_m')):
                coordinates(row)
            if kind == 'reading':
                require(row, 'unit instrument uncertainty context')
                check(type(row['value']) in (int, float) and math.isfinite(row['value'])
                      and row['value'] >= 0 and date != 'unknown', 'Bad measurement')
            if kind == 'photo':
                require(row, 'rights credit')
                if 'image' in row:
                    path = row['image']
                    check(re.fullmatch(r'images/[a-z0-9_-]+\.(jpg|jpeg|png|webp)', path)
                          and Path(path).is_file() and not Path(path).is_symlink(), 'Bad image')
                    assets.add(path)
            else:
                check('image' not in row, 'Only photos can have images')
            records[register(row)] = row
        check(len(lap['next']) <= 3, 'Too many leads')
        for follow in lap['next']:
            require(follow, 'basis')
            check(follow['basis'] in sources or follow['basis'] in records or
                  follow['basis'] == 'gap', 'Invalid lead basis')
            enqueue(follow, topic, i)
        history.append(dict(lap, number=i, topic=topic, question=lead['question']))
    ranked = sorted(queue.values(), key=lambda x: (counts[x['topic']], x['born']))
    return dict(questions=seeds, laps=history, queue=ranked), assets


def build(data):
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', r'\u003c')
    template = Path('tools/hub.html').read_text(encoding='utf8')
    Path('index.html').write_bytes(template.replace('__ARCHIVE__', payload).encode())


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def branch():
    check(git('branch', '--show-current') == 'main', 'Use main')
    check(git('remote', 'get-url', 'origin'), 'Missing origin')


def clean():
    check(not git('status', '--porcelain'), 'Preserve local work; checkout must be clean')


def push():
    head = git('rev-parse', 'HEAD')
    git('push', 'origin', 'HEAD:refs/heads/main')
    check(git('ls-remote', 'origin', 'refs/heads/main').split()[0] == head, 'Unverified push')
    print('Verified origin/main', head)


def main(action):
    if action in ('start','publish','retry'):
        branch()
        if action != 'publish':
            clean()
        git('fetch', 'origin', 'main')
        remote = git('rev-parse', 'FETCH_HEAD')
        if action == 'start':
            git('merge', '--ff-only', remote)
        if action == 'retry':
            if remote != git('rev-parse', 'HEAD'):
                check(git('rev-parse', 'HEAD^') == remote and
                      re.fullmatch('GNAL lap [0-9]{6}', git('log','-1','--format=%s')),
                      'Expected one pending lap on top of origin/main')
            archive()
            return push()
        check(remote == git('rev-parse','HEAD'), 'Diverged or unpublished lap')
    data, assets = archive()
    laps = data['laps']
    if action in ('start','queue'):
        print('Next file: data/laps/%06d.json' % (len(laps)+1))
        for lap in laps[-3:]:
            print(lap['number'], lap['summary'])
        print(json.dumps(data['queue'][:10], indent=2, ensure_ascii=False))
    elif action in ('build','publish'):
        build(data)
        if action == 'publish':
            check(laps and not git('diff','--cached','--name-only'), 'Need one unstaged lap')
            path = 'data/laps/%06d.json' % len(laps)
            new = set(git('ls-files','--others','--exclude-standard').splitlines())
            changed = set(git('diff','--name-only').splitlines())
            current = {r['image'] for r in laps[-1]['records'] if 'image' in r}
            check(path in new and new <= {path} | (assets & current) and changed == {'index.html'},
                  'Expected a new lap, its images and regenerated hub only')
            git('add','--','index.html',*sorted(new))
            git('commit','-m','GNAL lap %06d' % len(laps))
            push()
    print(len(laps), 'laps;', len(data['queue']), 'open leads')


if __name__ == '__main__':
    os.chdir(ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start','queue','check','build','publish','retry'])
    try:
        main(parser.parse_args().action)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
