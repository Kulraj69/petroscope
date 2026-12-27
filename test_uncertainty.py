import unittest
from datetime import date,timedelta
from uncertainty import assess,band
from scorecard import score


class IntegrityTests(unittest.TestCase):
    def test_cutoff(self):
        row=dict(series='WTI optical',issued='2026-12-28T00:00:00+00:00',target='2027-01-01')
        self.assertEqual(score(row,{}, {},'now')['status'],'Late')
        self.assertEqual(score(dict(row,issued='2026-12-27T23:59:59+00:00'),{}, {},'now')['status'],'Pending')
        self.assertEqual(score(dict(row,series='Stocks'),{}, {},'now')['status'],'Pending')

    def test_window(self):
        h=[[str(date(2025,1,3)+timedelta(weeks=i)),None,80,80+i,None] for i in range(70)]
        self.assertIsNone(band(h,h[24][0],80))
        self.assertEqual(band(h,h[-1][0],80)['n'],52)
        self.assertEqual(len(assess(h)['checks']),43)
        before=band(h,h[31][0],80)
        for r in h[32:]:
            r[3]=1000
        self.assertEqual(before,band(h,h[31][0],80))

    def test_settlement(self):
        row=dict(series='WTI lagged daily',forecast=80,base=77,interval=dict(low=75,high=85),
                 issued='2026-12-27T00:00:00+00:00',target='2027-01-01')
        self.assertTrue(score(row,{'2027-01-01':[85,0]}, {},'now')['covered'])

    def test_numpy_serialization(self):
        import json
        import numpy as np
        history=[[str(date(2025,1,3)+timedelta(weeks=i)),None,80,np.float64(85),None] for i in range(30)]
        self.assertEqual(json.loads(json.dumps(assess(history)))['hits'],3)
