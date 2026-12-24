from datetime import datetime, timedelta, timezone
import unittest

from atlas_bridge import feature, update, VERSION


class OpticalTests(unittest.TestCase):
    def setUp(self):
        self.d = datetime(2026,12,24,tzinfo=timezone.utc)
        self.t = int(self.d.timestamp())
        self.snapshot = dict(checked=self.d.isoformat(),observations=[
            ['2026-12-19','S2_T14SQE_X',[50]*19],['2026-12-14','S2_T14SQE_Y',[65]*19]])
        self.state = dict(version=VERSION,rows=[])
        self.ref = dict(target='2027-01-08',start='2027-01-02',candidate=.2,control=.18,
                        issued=self.t-3600,evidence='a')
        self.public = dict(version='energy-v1',checked=self.t,arms={'storage':dict(rows=[self.ref])})

    def test_warmup_frozen_and_settlement_without_fresh_scene(self):
        update(self.state,self.public,self.snapshot,self.t)
        row = self.state['rows'][0]
        self.assertNotIn('augmented',row)
        self.assertEqual(row['optical']['change'],15)
        self.snapshot['observations'][0][2] = [80]*19
        update(self.state,self.public,self.snapshot,self.t+1)
        self.assertEqual(len(self.state['rows']),1)
        self.assertEqual(row['optical']['change'],15)
        later = self.t + 24*86400
        self.ref.update(y=1,actual=110,resolved=later)
        self.public['checked']=later
        update(self.state,self.public,{},later)
        self.assertEqual(self.state['score']['resolved'],1)
        self.assertEqual(self.state['score']['pairs'],0)

    def test_coverage_and_staleness(self):
        self.snapshot['observations'][0][2]=[None]*10+[22]*9
        with self.assertRaises(ValueError):
            feature(self.snapshot,self.t)
        with self.assertRaises(ValueError):
            update(self.state,self.public,self.snapshot,self.t+4*86400)
        self.ref['start']='2026-12-24'
        update(self.state,self.public,self.snapshot,self.t)
        self.assertEqual(self.state['rows'],[])

    def test_optical_residual_model_only_after_warmup(self):
        for i in range(12):
            target = (self.d-timedelta(weeks=i+1)).date().isoformat()
            self.state['rows'].append(dict(target=target,y=1,storage=.2,issued=self.t-200*86400,
                                           resolved=self.t-1,evidence='a',optical={'change':i}))
            self.public['arms']['storage']['rows'].append(dict(self.ref,target=target,y=1))
        update(self.state,self.public,self.snapshot,self.t)
        self.assertAlmostEqual(self.state['rows'][-1]['augmented'],.6)
        self.assertEqual(len(self.state['rows'][-1]['neighbors']),8)
