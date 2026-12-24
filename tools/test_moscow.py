import unittest
from discover import stationary, rows
from calibrate import calibrate


class TestRows(unittest.TestCase):
    def test_moving_and_stationary(self):
        fixed=[[i*50,100+i*5,46,24,.9] for i in range(5)]
        frames=[fixed+[[i*100,400,45,20,.8]] for i in range(4)]
        self.assertEqual([len(row) for row in rows(stationary(frames))],[5])
        self.assertEqual(rows(stationary(frames[:2])),[])

    def test_ground(self):
        def point(x,y):
            return [x,y,37+x*1e-6,55+y*1e-6]
        data=dict(control=[point(0,0),point(0,200),point(200,200),point(200,0)],
                  checks=[point(40,80),point(140,170)],
                  bays=[dict(ground=[100,100],designated=True,emptyReference=list(range(100)))])
        self.assertAlmostEqual(calibrate(data)[0]['point'][0],37.0001)
        data['checks'][0][2]+=.0001
        with self.assertRaises(ValueError):
            calibrate(data)
