import unittest
from fastapi.testclient import TestClient
from app import app, load, forecast, satellite
from tempfile import NamedTemporaryFile
import numpy as np

class Tests(unittest.TestCase):
    def test_report(self):
        report = TestClient(app).get('/report').json()
        self.assertGreater(report['models']['WTI']['n'], 500)

    def test_future_isolation(self):
        d,y = load()
        original = forecast(d,y,0,2)['history'][0]
        y[d.index(original['origin'])+1:] += 20
        changed = forecast(d,y,0,2)['history'][0]
        self.assertEqual(original['forecast'],changed['forecast'])
        self.assertNotEqual(original['actual'],changed['actual'])

    def test_cutoff(self):
        d,_ = load()
        with NamedTemporaryFile('w') as f:
            f.write('available,fill\n2015-01-08,0.4\n2015-01-09,0.7\n')
            f.flush()
            a = satellite(d,f.name)
            self.assertEqual(list(a[:2]),[0.4,0.7])
            self.assertTrue(np.isnan(a[2]))
