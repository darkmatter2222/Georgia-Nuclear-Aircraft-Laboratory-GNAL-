"""Synthetic data only. No network or credentials required."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import gnal
import loop
import live
import ship
from unittest.mock import patch


def example():
    query = gnal.read('data/questions.json')[0]['query']
    return dict(date='2000-01-01', lead='site', summary='Synthetic test',
                searches=[dict(query=q, outcome='test') for q in (query, 'identifier', 'counterexample')],
                sources=[dict(id=s, title='Test', publisher='Test', published='unknown',
                              type='test', family=s, url='https://example.org/'+s, search=1)
                         for s in ('aa','bb')],
                records=[dict(id='ev-test', kind='event', date='1999', title='</script><script>alert(1)</script>',
                              detail='Test', rationale='Test', status='confirmed',
                              evidence=[dict(source=s, stance='supports', locator='p. 1', note='Test')
                                        for s in ('aa','bb')])],
                next=[dict(id='test-lead', basis='aa', question='Test?', query='new search', test='Test')])

class Archive(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        Path('work/data/laps').mkdir(parents=True)
        os.chdir('work')
        shutil.copy(ROOT/'data/questions.json','data')
        shutil.copytree(ROOT/'tools','tools')
        Path('images').mkdir()
        for name in ('hot-cell-2015.webp', 'dawson-illustration.webp'):
            (Path('images')/name).write_bytes(b'fixture')
        self.lap = example()
        self.lap.update(communitySearch=2, faq=[dict(
            id='test-question', question='Did the test event occur?',
            answer='Yes. Two synthetic sources support the test event.',
            technical='The two fixture sources cite independent observations of the event in the test archive.',
            topic='History', verdict='Reported', records=['ev-test'])])

    def save(self):
        Path('data/laps/000001.json').write_text(json.dumps(self.lap), encoding='utf8')

    def test_lineage_and_html(self):
        self.save()
        data, _ = gnal.archive()
        self.assertEqual(data['queue'][-1]['id'],'test-lead')
        gnal.build(data)
        self.assertNotIn('<script>alert',Path('index.html').read_text(encoding='utf8'))

    def test_timeline_render(self):
        self.save()
        data, _ = gnal.archive()
        gnal.build(data)
        html = Path('index.html').read_text(encoding='utf8')
        self.assertIn("ol.className = 'timeline'", html)
        self.assertIn("function timeline(box, q, status)", html)

    def test_event_needs_support(self):
        self.lap['records'][0]['status'] = 'refuted'
        for cite in self.lap['records'][0]['evidence']:
            cite['stance'] = 'contradicts'
        self.save()
        with self.assertRaises(ValueError):
            gnal.archive()

    def test_reprints(self):
        self.lap['sources'][1]['family']='AA'
        self.save()
        with self.assertRaises(ValueError):
            gnal.archive()

    def test_bad_coordinates(self):
        self.lap['records'][0].update(kind='place',lat=100,lon=0,accuracy_m=10,method='test')
        self.save()
        with self.assertRaises(ValueError):
            gnal.archive()

    def test_loop(self):
        self.lap['next'][0]['query']=' IDENTIFIER '
        self.save()
        with self.assertRaises(ValueError):
            gnal.archive()

    def test_missing_source(self):
        self.lap['sources'].pop()
        self.save()
        with self.assertRaises(KeyError):
            gnal.archive()

    @patch('live.wait')
    @patch('inbox.review')
    def test_git_cycle(self, review, wait):
        git = gnal.git
        git('init','-b','main')
        Path('.gitignore').write_text('.scratch/\n__pycache__/\n')
        git('config','user.name','Test')
        git('config','user.email','test@example.org')
        git('init','--bare','-b','main','../origin.git')
        git('remote','add','origin','../origin.git')
        gnal.main('build')
        git('add','.')
        git('commit','-m','seed')
        git('push','origin','main')
        gnal.main('start')
        self.save()
        other = Path('unrelated.txt')
        other.touch()
        with self.assertRaises(ValueError):
            gnal.main('publish')
        other.unlink()
        Path('data/laps/000001.json').unlink()
        gnal.main('build')
        def simulate_agent(*args, **kwargs):
            self.save()
            gnal.main('publish')
        with patch.object(loop, 'subprocess') as runner:
            runner.run.side_effect = simulate_agent
            self.assertTrue(loop.cycle('opencode'))
        self.assertEqual(git('rev-parse','HEAD'),git('ls-remote','origin','main').split()[0])
        gnal.main('retry')

    def shared(self):
        git = gnal.git
        git('init', '-b', 'main')
        git('config', 'user.name', 'Test')
        git('config', 'user.email', 'test@example.org')
        Path('.gitignore').write_text('.scratch/\n__pycache__/\n')
        git('init', '--bare', '-b', 'main', '../origin.git')
        git('remote', 'add', 'origin', '../origin.git')
        gnal.main('build')
        git('add', '.')
        git('commit', '-m', 'seed')
        git('push', 'origin', 'main')
        git('clone', '../origin.git', '../other')
        self.save()
        gnal.main('build')

    def other_lap(self, same=False):
        row = example()
        row['summary'] = 'Independent research'
        if not same:
            row.update(lead='reactors', records=[], sources=[], next=[])
            for search, query in zip(row['searches'], [gnal.read('data/questions.json')[1]['query'],
                                                       'second agent a', 'second agent b']):
                search['query'] = query
        folder = Path('../other/data/laps')
        folder.mkdir(exist_ok=True)
        (folder/'000001.json').write_text(json.dumps(row))
        def run(*args):
            gnal.git('-C', '../other', *args)
        run('add', 'data')
        run('-c', 'user.name=Other', '-c', 'user.email=test@example.org', 'commit', '-m', 'concurrent')
        run('push', 'origin', 'main')

    @patch('live.wait')
    def test_push_race_and_deployment_recovery(self, wait):
        self.shared()
        original = gnal.git
        pushes = []
        def race(*args):
            if args[0] == 'push':
                if not pushes:
                    self.other_lap()
                pushes.append(args)
            return original(*args)
        wait.side_effect = ValueError('Deployment failed')
        with patch.object(ship, 'git', race), self.assertRaisesRegex(ValueError, 'Deployment failed'):
            ship.ship()
        self.assertEqual(len(pushes), 2)
        self.assertEqual(gnal.read('data/laps/000002.json'), self.lap)
        self.assertEqual(gnal.read('data/laps/000001.json')['lead'], 'reactors')
        self.assertTrue(ship.RECEIPT.exists())
        wait.side_effect = None
        ship.verify()
        self.assertFalse(ship.RECEIPT.exists())
        gnal.clean()

    def test_same_lead_preserves_draft(self):
        self.shared()
        self.other_lap(same=True)
        head = gnal.git('rev-parse', 'HEAD')
        with self.assertRaises(subprocess.CalledProcessError):
            ship.ship()
        self.assertEqual(head, gnal.git('rev-parse', 'HEAD'))
        self.assertEqual(self.lap, gnal.read('data/laps/000001.json'))

    def test_live_gate(self):
        self.save()
        sha = 'a' * 40
        responses = [sha, f'Timeline href="{live.BASE}" {live.BASE}faq/ class="page-updated"',
                     '<urlset>'+''.join(f'<url><loc>{live.BASE}{path}</loc><lastmod>2026-01-01</lastmod></url>'
                                         for path in ('', 'faq/test/'))+'</urlset>',
                     'id="answers"',
                     'class="answer" class="technical" class="refs" class="refs" class="page-updated"',
                     f'href="{live.BASE}journal/000001/" Synthetic test']
        with patch('live.get', side_effect=responses), patch('live.runs', return_value=[
                dict(head_sha=sha, html_url='run', conclusion='success')]):
            live.wait(sha, 1, timeout=1)
        with patch('live.runs', return_value=[
                dict(head_sha=sha, html_url='run', conclusion='failure', id=123)]):
            with self.assertRaisesRegex(ValueError, 'log-failed'):
                live.wait(sha, 1, timeout=1)
        with patch('live.get', side_effect=responses[:-1] + ['stale']):
            with self.assertRaisesRegex(ValueError, 'journal'):
                live.probe(sha, 1)
