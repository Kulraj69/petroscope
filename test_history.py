import unittest
from history import ROOT
from app import load,forecast
import csv
import numpy as np


class ReplayTests(unittest.TestCase):
    def test_record(self):
        dates,y=load()
        with (ROOT/'2025.csv').open() as f:
            rows=list(csv.DictReader(f))
        for name,col,h in [('WTI',0,2),('Stocks',1,1)]:
            expected={str(r['target']):r for r in forecast(dates,y,col,h)['history']}
            selected=[r for r in rows if r['series']==name]
            self.assertEqual(len(set(r['target'] for r in selected)),52)
            for row in selected:
                ref=expected[row['target']]
                self.assertEqual(str(ref['origin']),row['input_week'])
                self.assertAlmostEqual(ref['forecast'],float(row['original']),places=5)
                self.assertAlmostEqual(ref['actual'],float(row['actual']))

    def test_missing_target(self):
        dates,y=load()
        y[99,0]=np.nan
        result=forecast(dates,y,0,2)
        self.assertTrue(np.isfinite(result['mae']['forecast']))
