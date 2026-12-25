import unittest
from datetime import date
import numpy as np
from volume import barrels,gap_estimate
from volume_replay import inputs


class VolumeTests(unittest.TestCase):
    def test_geometry(self):
        along=np.tile(np.arange(-35,36,10),3)
        across=np.repeat([-10,0,10],8)
        pixels=np.where(along>=25,55,210)
        gap=gap_estimate(pixels,along,across,40,30)
        self.assertTrue(9<gap<14)
        self.assertIsNone(gap_estimate(np.full_like(pixels,200),along,across,40,30))

    def test_bounds(self):
        low,v,high=barrels(30,8,30,True)
        self.assertAlmostEqual(v,177849,delta=10)
        self.assertTrue(low<v<high)
        self.assertIsNone(barrels(30,19,30,True))

    def test_availability(self):
        sample=dict(day='2025-01-15',available='2025-02-03',contrast=.3,fraction=.8)
        a,b,m=inputs([date(2025,1,17),date(2025,1,31),date(2025,4,4)],{'a':[sample]})
        np.testing.assert_allclose(b[:,0],[0,.3,0])
        np.testing.assert_equal(m[:,0],[0,1,0])
