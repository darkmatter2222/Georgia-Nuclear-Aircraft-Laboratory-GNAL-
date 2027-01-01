"""Publish one independent draft from an isolated checkout of the latest main."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

import gnal
import live
from gnal import git, check

RECEIPT = Path('.scratch/gnal-push.json')


def fetch():
    git('fetch', 'origin', 'main')
    return git('rev-parse', 'FETCH_HEAD')


def verify():
    gnal.branch()
    if RECEIPT.exists():
        receipt = gnal.read(RECEIPT)
        sha, number = receipt['sha'], receipt['number']
    else:
        # A docs-only HEAD may have no Pages run.
        sha = git('log', '-1', '--format=%H', '--', 'index.html', 'data', 'images',
                  'tools', '.github/workflows/pages.yml')
        number = len(gnal.archive()[0]['laps'])
    check(sha and live.contains(sha, fetch()), 'Target is not on origin/main')
    live.wait(sha, number)
    if RECEIPT.exists():
        RECEIPT.replace(RECEIPT.with_name('gnal-last.json'))


def draft():
    check(not git('diff', '--cached', '--name-only'), 'Unstage changes before shipping')
    changed = set(git('diff', '--name-only').splitlines())
    check(changed <= {'index.html'}, 'Preserve unrelated tracked edits')
    new = set(git('ls-files', '--others', '--exclude-standard').splitlines())
    data, assets = gnal.archive()
    number = len(data['laps'])
    import faq
    faq.validate_scan(data['laps'][-1])
    lap = f'data/laps/{number:06}.json'
    check(lap in new, 'Expected one new JSON lap')
    images = {r['image'] for r in data['laps'][-1]['records'] if 'image' in r}
    check(new <= {lap} | (assets & images), 'Preserve unrelated untracked files')
    return lap, new - {lap}, {p: Path(p).read_bytes() for p in new | changed}


def candidate(work, remote, lap, images, files):
    git('worktree', 'add', '--quiet', '--detach', str(work), remote)
    try:
        (work/"data/laps").mkdir(exist_ok=True)
        (work/"images").mkdir(exist_ok=True)
        existing = sorted((work/'data/laps').glob('*.json'))
        number = len(existing) + 1
        dest = f'data/laps/{number:06}.json'
        for old in existing:
            if old.read_bytes().replace(b'\r\n', b'\n') == files[lap].replace(b'\r\n', b'\n'):
                return git('-C', str(work), 'log', '-1', '--format=%H', '--',
                           'data/laps/' + old.name), int(old.stem)
        for image in images:
            path = work/image
            check(not path.exists(), f'Image name conflict: {image}')
            path.write_bytes(files[image])
        (work/dest).write_bytes(files[lap])
        for args in (['gnal.py', 'build'], ['publish_site.py'], ['check_site.py']):
            subprocess.run([sys.executable, 'tools/' + args[0], *args[1:]], cwd=work, check=True)
        def run(*args):
            return git('-C', str(work), *args)
        run('add', '--', 'index.html', dest, *sorted(images))
        run('commit', '-m', f'GNAL lap {number:06}')
        sha = run('rev-parse', 'HEAD')
        try:
            git('push', 'origin', sha + ':refs/heads/main')
        except subprocess.CalledProcessError:
            tip = fetch()
            if not live.contains(sha, tip):
                if tip != remote:
                    return None
                raise
        check(live.contains(sha, fetch()), 'Push not confirmed on main')
        return sha, number
    finally:
        # Only this disposable build tree is removed. The draft stays in place.
        git('worktree', 'remove', '--force', str(work))


def ship():
    gnal.branch()
    check(not RECEIPT.exists(), 'Run python tools/gnal.py verify for the previous push first')
    lap, images, files = draft()
    base = git('rev-parse', 'HEAD')
    for _ in range(4):
        remote = fetch()
        check(live.contains(base, remote), 'Local commits diverged. Preserve and reconcile them first.')
        with tempfile.TemporaryDirectory() as temp:
            result = candidate(Path(temp)/'build', remote, lap, images, files)
        if result:
            break
    else:
        raise ValueError('Main kept advancing. Draft preserved. Retry ship.')
    sha, number = result
    print('Verified origin/main', sha, 'lap', number, flush=True)
    RECEIPT.parent.mkdir(exist_ok=True)
    RECEIPT.write_text(json.dumps(dict(sha=sha, number=number)), encoding='utf8')
    check(git('rev-parse', 'HEAD') == base and draft()[2] == files,
          'Checkout changed during publication. Preserve local edits and run verify.')
    backup = Path(tempfile.mkdtemp(dir=RECEIPT.parent, prefix='published-'))
    print('Draft backup:', backup)
    for name in files:
        dest = backup/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(name, dest)
    if 'index.html' in files:
        git('restore', '--worktree', '--', 'index.html')
    git('merge', '--ff-only', sha)
    verify()
