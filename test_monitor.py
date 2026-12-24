import unittest
from unittest.mock import patch
import numpy as np
from monitor import sample, TANKS


class TestMask(unittest.TestCase):
    def test_clouds_and_nodata(self):
        image = np.full((73,90,4),200,dtype=np.uint8)
        scl = np.full((36,45,4),5,dtype=np.uint8)
        for label,alpha,expected in [(5,255,200),(9,255,None),(4,0,None)]:
            with self.subTest(label=label,alpha=alpha):
                scl[:,:,0] = label
                image[:,:,3] = alpha
                with patch("monitor.tile",side_effect=[image,scl]):
                    values,_ = sample("test")
                    self.assertEqual(values,[expected]*len(TANKS))
