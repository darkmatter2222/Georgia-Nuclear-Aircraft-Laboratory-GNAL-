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
        self.lap = example()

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
        self.assertIn("ol.className='timeline'", html)
        self.assertIn("function timeline(box,q,status)", html)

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

    def test_git_cycle(self):
        git = gnal.git
        git('init','-b','main')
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
