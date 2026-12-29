import tempfile,time,unittest,json
from pathlib import Path
from collector import sanitize,report,snapshot,write_snapshot,rows,lock
class CollectorTest(unittest.TestCase):
    def tearDown(self):
        with lock:rows.clear()
    def test_valid_and_expired(self):
        t=time.time()*1000
        r={'time':t,'states':['occupied']+['unknown']*19,'secret':'not exported'}
        self.assertEqual(sanitize('metropolia',r,t),{'time':t,'states':r['states']})
        self.assertIsNone(sanitize('metropolia',r,t+90000))
        self.assertIsNone(sanitize('metropolia',{**r,'states':['free']*20},t))
        self.assertIsNone(sanitize('unknown',r,t))
        report('metropolia',r)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'observations.json'
            write_snapshot(p)
            self.assertEqual(json.loads(p.read_text()),snapshot())
            self.assertNotIn('secret',p.read_text())
            report('metropolia',None)
            write_snapshot(p)
            self.assertEqual(json.loads(p.read_text()),{})
