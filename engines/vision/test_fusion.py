import unittest
from datetime import datetime, timedelta, timezone
from fusion import Observation, fuse

now = datetime(2020, 1, 1, tzinfo=timezone.utc)
old = now - timedelta(seconds=1)
a = Observation('a', 'lot:1', now, 'free')
b = Observation('b', 'lot:1', now, 'occupied')


def combine(*rows):
    return fuse(rows, space='lot:1', at=now, max_age=timedelta(seconds=5),
                allowed_sources={'a', 'b'})


class FusionTest(unittest.TestCase):
    def test_conflict_and_duplicates(self):
        self.assertEqual(combine(a, a, b)['state'], 'unknown')
        self.assertEqual(combine(a, b), combine(b, a, a))

    def test_latest(self):
        self.assertEqual(combine(a, Observation('a', 'lot:1', old, 'occupied'))['state'], 'free')
        self.assertEqual(combine(a, Observation('a', 'lot:1', now, 'occupied'))['state'], 'unknown')

    def test_ignore(self):
        self.assertEqual(combine(
            Observation('a', 'other', now, 'free'),
            Observation('x', 'lot:1', now, 'free'),
            Observation('a', 'lot:1', now, 'free', 'demo'),
            Observation('a', 'lot:1', None, 'free'),
            Observation('a', 'lot:1', now+timedelta(seconds=1), 'free'),
            Observation('a', 'lot:1', now-timedelta(seconds=6), 'free')
        )['evidence'], [])

    def test_agreement(self):
        result = combine(a, Observation('b', 'lot:1', old, 'free'))
        self.assertEqual(result['state'], 'free')
        self.assertEqual(len(result['evidence']), 2)
        self.assertEqual(combine()['state'], 'unknown')
