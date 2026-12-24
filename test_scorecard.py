import unittest
from scorecard import score
from signals import features
import numpy as np

class RecordTests(unittest.TestCase):
    row=dict(series='WTI',issued='2026-12-24T12:00:00+00:00',target='2027-01-01',forecast=81,base=79)

    def test_first_seen_and_late(self):
        frozen={}
        def check(value,row=self.row):
            return score(row,{'2027-01-01':[value,24]},frozen,'now')
        self.assertEqual(score(self.row,{},frozen,'now')['status'],'Pending')
        self.assertEqual(check(82)['status'],'Win')
        self.assertEqual(check(78)['actual'],82)
        self.assertEqual(check(78,dict(self.row,issued='2027-01-01T00:00:00+00:00'))['status'],'Late')

    def test_future_independence(self):
        raw=np.ones((10,7))
        y=np.ones((10,2))
        before=features(y,raw)
        raw[-1]=100
        np.testing.assert_equal(before[:-1],features(y,raw)[:-1])
