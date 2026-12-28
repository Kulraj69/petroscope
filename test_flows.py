import unittest
from flows import curve,predict,window,date,DAY
from scorecard import score


class FlowsTests(unittest.TestCase):
    def test_missing_day(self):
        end=date(2026,12,20)
        a={end-i*DAY:[2,10] for i in range(35)}
        self.assertEqual(window(a,end),[14,14,70,0])
        del a[end]
        with self.assertRaises(ValueError):
            window(a,end)

    def test_embargo(self):
        origin=date(2026,12,18)
        x=dict(Tankers=[.2])
        past=[(origin-i*DAY,x,80,dict(Daily=78)) for i in range(20)]
        first=predict(origin,80,x,past)
        past.append((origin+DAY,x,200,dict(Daily=81)))
        self.assertEqual(first,predict(origin,80,x,past))
        self.assertIsNone(predict(origin,80,x,past[:19]))

    def test_curve_dates(self):
        def sample(s):
            return dict(name=s,expiration=20270120,close=80,time=1798412400+int('G' in s))
        with self.assertRaises(ValueError):
            curve(date(2026,12,28),sample)

    def test_adaptive_score(self):
        r=dict(series='WTI adaptive',target='2027-01-01',issued='2026-12-25T00:00:00+00:00',base=80,daily=82,forecast=83)
        self.assertEqual(score(r,{'2027-01-01':[84,0]}, {},'now')['daily_error'],2)
