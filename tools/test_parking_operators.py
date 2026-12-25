import unittest
from parking_operators import a1_inventory
class TestParkingOperators(unittest.TestCase):
    def test_booking_counts_are_not_occupancy(self):
        u='https://a1park.com/parking/1002/'
        def html(a,t,i):return f'<span>СВОБОДНЫХ МЕСТ {a}</span><span>ВСЕГО МЕСТ {t}</span><span>НОМЕР ПАРКОВКИ {i}</span>'
        self.assertEqual(a1_inventory(u,html(129,130,1002))['map_availability'],'unknown')
        self.assertIsNone(a1_inventory(u,html(129,130,1002))['observed_at'])
        self.assertEqual(a1_inventory(u,html(4,3,1002))['status'],'invalid-count')
        self.assertEqual(a1_inventory(u,html(4,5,1003))['status'],'not-matched')
