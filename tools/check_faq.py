"""Regression checks for publication, revisions and duplicate detection."""
from unittest.mock import patch
import faq


def verify():
    rows = {'one': {'evidence': [{'source': 'source-a'}]}}
    original = dict(id='example', question='Did GNAL have a train?',
                    answer='A photograph shows the train yard.', topic='History',
                    verdict='Reported', records=['one'], aliases=['Was there a railway?'])
    def compile_entries(*items):
        with patch.object(faq.Path, 'exists', return_value=False):
            return faq.collect([dict(faq=[original, *items])], rows)

    revision = dict(original, revision=2, answer='The catalog describes a rail yard.')
    assert compile_entries(revision) == {'example': revision}
    for bad in (original, dict(revision,revision=3), dict(revision, records=['missing']),
                dict(revision, verdict='Disputed'),
                *(dict(revision, id='second', revision=1, aliases=[], question=text)
                  for text in ['DID GNAL HAVE A TRAIN??', 'Did GNAL really have a train?',
                               'Was there a railway?'])):
        try:
            compile_entries(bad)
        except ValueError:
            continue
        raise AssertionError('FAQ validator missed '+str(bad))
    rows['one']['replacedBy'] = 'replacement'
    try:
        compile_entries()
    except ValueError:
        return
    raise AssertionError('Stale answer accepted')


if __name__ == '__main__':
    verify()
