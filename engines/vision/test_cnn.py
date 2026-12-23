import unittest
import numpy as np
import torch
from cnn import network, report, inputs


class CNNTest(unittest.TestCase):
    def test_uniform_crop(self):
        x = inputs([('id', np.zeros((40, 40), dtype=np.uint8), 0, '')])
        self.assertTrue(torch.isfinite(x).all())
        self.assertEqual(network().eval()(x).shape, (1, 2))

    def test_thresholds_and_axes(self):
        result = report([0, 1, 1, 0], np.array([.25, .249, .75, .5]))
        self.assertEqual(result['binary'], [[1, 1], [1, 1]])
        self.assertEqual(result['selective'], [[1, 0, 1], [1, 1, 0]])
