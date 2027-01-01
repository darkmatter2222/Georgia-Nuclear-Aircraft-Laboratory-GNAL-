"""Check the deployed revision and actual public responses, including CDN lag."""
import html
import json
import os
import re
import subprocess
import shutil
import time
from urllib.request import urlopen
from xml.etree import ElementTree as ET

from gnal import check, git, read
from publish_site import BASE

REPO = 'darkmatter2222/Georgia-Nuclear-Aircraft-Laboratory-GNAL-'


def get(url):
    with urlopen(url, timeout=15) as response:
        return response.read().decode('utf-8')


def contains(parent, child):
    return parent == child or subprocess.run(
        ['git', 'merge-base', '--is-ancestor', parent, child],
        stderr=subprocess.DEVNULL).returncode == 0


def probe(target, number=None):
    query = '?revision=' + str(time.time_ns())
    live = get(BASE + 'revision.txt' + query).strip()
    check(re.fullmatch('[a-f0-9]{40}', live), 'Invalid Pages revision')
    if live != target and not contains(target, live):
        git('fetch', 'origin', 'main')
        check(contains(target, live), f'Waiting for {target}, live is {live}')
    home = get(BASE + query)
    check(f'href="{BASE}"' in home and 'Timeline' in home, 'Missing homepage metadata or Timeline')
    sitemap = ET.fromstring(get(BASE + 'sitemap.xml' + query))
    urls = sitemap.findall('{*}url/{*}loc')
    check(any(u.text == BASE for u in urls), 'Homepage missing from public sitemap')
    faq_urls = [u.text for u in urls if u.text.startswith(BASE+'faq/') and u.text != BASE+'faq/']
    check(faq_urls and BASE+'faq/' in home, 'Missing FAQ directory')
    check('id="answers"' in get(BASE+'faq/'+query), 'Missing FAQ search')
    detail = get(faq_urls[-1]+query)
    check('class="answer"' in detail and 'class="technical"' in detail
          and detail.count('class="refs"') >= 2, 'Missing cited FAQ explanations')
    check('class="page-updated"' in home and 'class="page-updated"' in detail,
          'Missing public date')
    check(all(node.findtext('{*}lastmod') for node in sitemap.findall('{*}url')), 'Missing public lastmod')
    if number:
        path = f'journal/{number:06}/'
        journal = get(BASE + path + query)
        summary = read(f'data/laps/{number:06}.json')['summary']
        check(summary in html.unescape(journal) and f'href="{BASE}{path}"' in journal,
              'Published journal does not match this lap')
    return live


def runs():
    url = f'https://api.github.com/repos/{REPO}/actions/workflows/pages.yml/runs?branch=main&per_page=20'
    if shutil.which('gh'):
        proc = subprocess.run(['gh', 'api', url], capture_output=True, timeout=30)
        if proc.returncode == 0:
            return json.loads(proc.stdout)['workflow_runs']
    return json.loads(get(url))['workflow_runs']


def wait(target, number=None, workflow=False, timeout=900):
    deadline = time.monotonic() + timeout
    error = 'No matching deployment'
    last_run = ''
    while time.monotonic() < deadline:
        recent = []
        try:
            if not workflow:
                recent = runs()
                target_run = next((r for r in recent if r['head_sha'] == target), None)
                if target_run:
                    last_run = target_run['html_url']
                    if recent[0] == target_run and target_run['conclusion'] in ('failure', 'timed_out'):
                        error = f"Pages {target_run['conclusion']}. Inspect gh run view {target_run['id']} --log-failed"
                        break

            deployed = probe(target, number)
            if workflow:
                print('Verified public Pages content', deployed, BASE)
                return
            run = next((r for r in recent if r['head_sha'] == deployed), None)
            if run:
                last_run = run['html_url']
                if run['conclusion'] == 'success':
                    print('Verified deployment', deployed, last_run, BASE)
                    return
                error = f"Pages {run['status']} {run['conclusion']}"
        except (OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as exc:
            error = str(exc)
        print('Waiting for Pages:', error, last_run, flush=True)
        time.sleep(10 if workflow else 20)
    raise ValueError(f'Unverified deployment for {target}: {error}. {last_run} '
                     f'Inspect https://github.com/{REPO}/actions/workflows/pages.yml then rerun verify.')


if __name__ == '__main__':
    from pathlib import Path
    os.chdir(Path(__file__).resolve().parents[1])
    wait(git('rev-parse', 'HEAD'), len(list(Path('data/laps').glob('*.json'))),
         workflow=True, timeout=300)
