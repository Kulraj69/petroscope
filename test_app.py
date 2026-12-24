import unittest
from fastapi.testclient import TestClient
from app import app, load, forecast, satellite
from tempfile import NamedTemporaryFile
import numpy as np

class Tests(unittest.TestCase):
    def test_report(self):
        report = TestClient(app).get('/report').json()
        self.assertGreater(report['models']['WTI']['n'], 500)

    def test_future_isolation(self):
        d,y = load()
        original = forecast(d,y,0,2)['history'][0]
        y[d.index(original['origin'])+1:] += 20
        changed = forecast(d,y,0,2)['history'][0]
        self.assertEqual(original['forecast'],changed['forecast'])
        self.assertNotEqual(original['actual'],changed['actual'])

    def test_cutoff(self):
        d,_ = load()
        with NamedTemporaryFile('w') as f:
            f.write('available,fill\n2015-01-08,0.4\n2015-01-09,0.7\n')
            f.flush()
            a = satellite(d,f.name)
            self.assertEqual(list(a[:2]),[0.4,0.7])
            self.assertTrue(np.isnan(a[2]))

from vision import measure, build
import cv2
from pathlib import Path
from tempfile import TemporaryDirectory


def crop(px):
    y,x = np.indices((220,220))
    mask = (x-110)**2+(y-110)**2<=80**2
    roof = (x-110-px)**2+(y-110)**2<=80**2
    return np.where(mask,np.where(roof,190,30),95).astype(np.uint8)


class VisionTests(unittest.TestCase):
    def test_known_levels(self):
        for p in [10,20,30]:
            m = measure(crop(p),.5,45,270,80,20)
            self.assertAlmostEqual(m['fill'],1-p/40,delta=.06)

    def test_reject(self):
        for image,scale in [(crop(20),10),(crop(0),.5),(np.zeros((220,220),np.uint8),.5)]:
            with self.assertRaises(ValueError):
                measure(image,scale,45,270,80,20)

    def test_full_pipeline(self):
        from datetime import timedelta
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            d,y = load()
            lines = ["tank,acquired,available,file,scale,elevation,azimuth,diameter,height"]
            for p in [10,20,30]:
                cv2.imwrite(str(root/f"{p}.png"),crop(p))
            for i,day in enumerate(d[-120:]):
                lines.append(f"A,{day},{day+timedelta(days=1)},{10+i%3*10}.png,0.5,45,270,80,20")
            (root/'manifest.csv').write_text('\n'.join(lines))
            build(root,root/'panel.csv')
            m = forecast(d,y,0,2,satellite(d,root/'panel.csv'))
            self.assertGreater(m['n'],5)
            self.assertEqual(m['history'][-1]['origin'],d[-1])
