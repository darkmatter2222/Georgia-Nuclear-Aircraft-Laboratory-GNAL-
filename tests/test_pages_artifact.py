import sys
from pathlib import Path
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from pages_artifact import wait


class UploadVisibility(unittest.TestCase):
    name = 'gnal-pages-100-2'
    current = dict(id=52, name=name, expired=False, size_in_bytes=42)

    def test_delayed_index_and_previous_attempt(self):
        previous = dict(self.current, id=51, name='gnal-pages-100-1')
        fetch = Mock(side_effect=[[], [previous], [previous, self.current]])
        sleep = Mock()
        wait(self.name, '52', fetch, sleep)
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(sleep.call_count, 3)

    def test_never_deploy_ambiguous_or_unusable_artifact(self):
        for items in ([], [self.current, dict(self.current, id=51)],
                      [dict(self.current, id=51)], [dict(self.current, expired=True)],
                      [dict(self.current, size_in_bytes=0)]):
            fetch = Mock(return_value=items)
            with self.assertRaises(RuntimeError):
                wait(self.name, '52', fetch, Mock())
            self.assertEqual(fetch.call_count, 6)

    def test_transient_errors_and_permissions(self):
        wait(self.name, '52', Mock(side_effect=[TimeoutError(), [self.current]]), Mock())
        denied = Mock(side_effect=HTTPError('url', 403, 'denied', {}, None))
        with self.assertRaises(HTTPError):
            wait(self.name, '52', denied, Mock())
        denied.assert_called_once()
