import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from chronology import collect


def record(kind, date='1970', **extra):
    return dict(kind=kind, date=date, title='Test', detail='Test evidence',
                evidence=[dict(stance='supports')], **extra)


class Chronology(unittest.TestCase):
    def test_selection_and_order(self):
        records = dict(search=record('claim'), report=record('claim', timeline='Documents'),
                       photo=record('photo', '1960-06-23'), reading=record('reading', '1976'),
                       undated=record('event', 'unknown'), old=record('event', replacedBy='new'),
                       unplaced=record('photo', 'unknown'))
        self.assertEqual([x['record'] for x in collect(records, [])],
                         ['photo', 'report', 'reading', 'undated'])

    def test_multiple_dates_in_one_source(self):
        records = dict(source=record('claim', '2000'))
        item = dict(record='source', date='1958-06-09', category='Operations',
                    title='Startup', detail='Cited by a later report')
        first = dict(item, date='1958-04-09', title='Construction')
        self.assertEqual(collect(records, [item, first]), [first, item])
        with self.assertRaises(ValueError):
            collect(records, [item, item])
        with self.assertRaises(ValueError):
            collect(records, [dict(item, date='1958-02-30')])
        records['source']['replacedBy'] = 'new'
        self.assertEqual(collect(records, [item]), [])

    def test_no_unsupported_milestones(self):
        for bad in [record('claim', timeline='Search'), record('claim', 'unknown', timeline='Documents'),
                    dict(record('event'), evidence=[dict(stance='contradicts')])]:
            with self.assertRaises(ValueError):
                collect(dict(bad=bad), [])
