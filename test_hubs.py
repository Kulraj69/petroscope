import unittest
from hubs import HUBS, sample, ROOT
import numpy as np
import json


class HubTests(unittest.TestCase):
    def test_footprints(self):
        ids=set()
        for name,h in HUBS.items():
            w,s,e,n=h['bbox']
            data=json.loads((ROOT/'hubs'/f'{name}.json').read_text())
            for osm,x,y,r,tag in h['tanks']:
                self.assertNotIn(osm,ids)
                ids.add(osm)
                self.assertTrue(w<x<e and s<y<n and r>=17)
                self.assertIn(tag,('oil','crude_oil','?'))
            dates=[row[0] for row in data['rows']]
            self.assertEqual(dates,sorted(set(dates),reverse=True))
            for day,item,values in data['rows']:
                self.assertEqual(len(values),len(h['tanks']))
                self.assertTrue(all(v is None or 0<=v<=255 for v in values))
        self.assertGreater(len(ids),700)

    def test_mask(self):
        a=np.full((120,120,4),150,np.uint8)
        b=np.full_like(a,5)
        hub={'bbox':[0,0,.01,.01],'tanks':[[1,.005,.005,40,'oil']]}
        self.assertEqual(sample(hub,a,b),[150])
        b[:,:,0]=9
        self.assertEqual(sample(hub,a,b),[None])
