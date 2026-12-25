import unittest,json
from datetime import datetime,timedelta,timezone
import numpy as np
from review_layout import cnn,WEIGHTS,checked_frames,candidate_rows

class TestLayout(unittest.TestCase):
    def test_exported_cnn_reference(self):
        score=cnn(json.loads(WEIGHTS.read_text()))
        for i,expected in enumerate([2.2371e-14,.99968767,2.7408e-20]):
            self.assertAlmostEqual(score(np.arange(1600)*(i+1)*7%113),expected,delta=.001)
    def test_duplicate_and_repeated_time_rejected(self):
        rng=np.random.default_rng(5)
        image=rng.integers(0,255,(640,800,3),dtype=np.uint8)
        times=[datetime.now(timezone.utc)+timedelta(seconds=i*60) for i in range(3)]
        with self.assertRaises(ValueError):checked_frames([image]*3,times)
        with self.assertRaises(ValueError):checked_frames([image]*3,[times[0]]*3)
    def test_stationary_row_requires_all_frame_cnn_and_no_free_claim(self):
        rng=np.random.default_rng(42)
        frames=[rng.integers(0,255,(640,800,3),dtype=np.uint8) for _ in range(3)]
        fixed=[[i*60,100,44,25,.9] for i in range(1,5)]
        result=candidate_rows([fixed]*3,frames,lambda p:.99)
        self.assertEqual(len(result),1)
        self.assertEqual(len(result[0]),4)
        self.assertTrue(all(not r['designated'] for row in result for r in row))
        self.assertEqual(candidate_rows([fixed]*3,frames,lambda p:.10),[])
