import unittest
from datetime import datetime, timezone

from PIL import Image
import cnn
from full_frame import infer_frame
from singapore import parse


class FullTest(unittest.TestCase):
    def test_layout(self):
        im = Image.new('RGB', (100, 100))
        result = infer_frame(im, {'one': (0, 0, 20, 25)}, cnn.network())
        self.assertIn(result['one'], ('unknown', 'occupied', 'free'))
        with self.assertRaises(ValueError):
            infer_frame(im, {'bad': (80, 0, 25, 25)}, cnn.network())

    def test_facilities(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        def row(key, time, count='3'):
            return dict(carpark_number=key, update_datetime='2026-01-01T'+time,
                        carpark_info=[dict(lot_type='C', lots_available=count, total_lots='5')])
        parks = [row('a', '07:59'), row('a', '07:45'), row('b', '08:01'),
                 row('c', '07:10'), row('d', '08:00', '6')]
        records = parse({'items': [{'carpark_data': parks}]}, now)
        self.assertEqual([r['recent'] for r in records], [True, False, False])
        self.assertNotIn('parkingId', records[0])
