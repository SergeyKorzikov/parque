import io
import unittest

from PIL import Image
from vision import classify, features


class TestVision(unittest.TestCase):
    def test_abstain(self):
        self.assertEqual([classify(x) for x in (0, .25, .5, .75, 1)],
                         ['free', 'free', 'unknown', 'occupied', 'occupied'])

    def test_pixels(self):
        data = io.BytesIO()
        Image.new('RGB', (150, 150)).save(data, 'PNG')
        vector = features(data.getvalue())
        self.assertEqual(vector.shape, (128,))
        self.assertFalse(vector.any())
