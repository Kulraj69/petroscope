import unittest
from radar import features,adjust,replay,measure,date,timedelta,np


class RadarTests(unittest.TestCase):
    def test_asof(self):
        d=date(2025,5,1)
        a=[dict(day=str(d),available=str(d+timedelta(days=i)),contrast=v) for i,v in enumerate([2,5,100])]
        self.assertIsNone(features(a,d))
        self.assertEqual(features(a,d+timedelta(days=1)),3)
        self.assertIsNone(features(a,d+timedelta(days=56)))

    def test_reject_invalid(self):
        with self.assertRaises(ValueError):
            measure({},np.zeros((5,5)))

    def test_zero(self):
        self.assertEqual(adjust([(None,[2],4)], [0]),0)

    def test_no_future_targets(self):
        days=[date(2025,1,3)+timedelta(weeks=i) for i in range(40)]
        scenes=[dict(day=str(d),available=str(d),contrast=i%3) for i,d in enumerate(days)]
        history=[[str(d),'',80,78,0] for d in days]
        scores=replay(history,{'A':scenes})
        self.assertGreater(len(scores),0)
        history[-2][3]=200
        self.assertEqual(scores[-1][2],replay(history,{'A':scenes})[-1][2])
