from datetime import date,timedelta
from unittest import TestCase
from upgrade import anchor,calibration
import numpy as np


class AuditTests(TestCase):
    def test_cutoff(self):
        origin=date(2026,12,18)
        self.assertEqual(anchor({origin:10,origin+timedelta(days=4):99},origin),(str(origin),10))
        self.assertIsNone(anchor({origin-timedelta(days=2):1},origin))

    def test_future_and_provisional(self):
        days=[date(2025,1,3)+timedelta(weeks=i) for i in range(15)]
        rows=[dict(day=str(d),available=str(d),contrast=i) for i,d in enumerate(days)]
        rows[0]['available']='2030-01-01'
        rows[-1]['provisional']=True
        report=calibration(days,np.ones((15,2)),rows)
        self.assertEqual(report['n'],1)
        self.assertEqual(len(report['pairs']),14)
