"""Publish compact readings without treating optical changes as oil volume."""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import cv2
import httpx
import numpy as np
from app import report

PC = "https://planetarycomputer.microsoft.com/api/"
BBOX = "-96.759,35.940,-96.750,35.9473"
META = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/0/query"
OUT = Path("monitoring/current.json")
# Center and approximate radius on a 440-unit north-up USDA NAIP reference.
TANKS = [[66,52,14],[64,110,9],[64,143,9],[60,194,17],[60,251,18],
         [212,45,10],[212,106,12],[226,159,10],[376,105,16],[375,148,11],
         [68,338,8],[141,337,8],[289,338,8],[240,361,8],[198,397,8],
         [288,391,8],[69,414,8],[141,414,8],[331,416,8]]


def get(url, **params):
    r = httpx.get(url, params=params, timeout=45, follow_redirects=True)
    r.raise_for_status()
    return r


def tile(item, band):
    r = get(PC+"data/v1/item/bbox/"+BBOX+".png",collection="sentinel-2-l2a",
            item=item,assets=band)
    a = cv2.imdecode(np.frombuffer(r.content,np.uint8),-1)
    if a is None or a.ndim!=3 or a.shape[2]!=4:
        raise ValueError("Expected masked image")
    return a


def sample(item):
    im = tile(item,"visual")
    scl = tile(item,"SCL")
    h,w = im.shape[:2]
    mask = cv2.resize((np.isin(scl[:,:,0],[4,5]) & (scl[:,:,3]>0)).astype('uint8'),
                      (w,h),interpolation=cv2.INTER_NEAREST)
    y,x = np.indices((h,w))
    readings = []
    for cx,cy,r in TANKS:
        roi = ((x+.5)*440/w-cx)**2+((y+.5)*440/h-cy)**2 <= r*r
        good = roi & (mask>0) & (im[:,:,3]>0)
        readings.append(round(float(im[good,:3].mean())) if good.sum()>=max(5,roi.sum()*.8) else None)
    return readings,base64.b64encode(cv2.imencode(".jpg",im[:,:,:3])[1]).decode()


def update():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    now = datetime.now(timezone.utc).isoformat()
    meta = old.get("meta")
    try:
        fields = get(META,geometry="-96.7545,35.94365",geometryType="esriGeometryPoint",
                     inSR=4326,outFields="*",returnGeometry="false",f="json").json()["features"]
        a = min((f["attributes"] for f in fields if f["attributes"]["SRC_RES"]),key=lambda f:f["SRC_RES"])
        meta = [a[k] for k in ("SRC_DATE","SRC_RES","SRC_DESC","NICE_DESC")]
    except Exception as e:
        print("Reference metadata retained",type(e).__name__)
    rows = old.get("observations",[])
    preview = old.get("image")
    checked = old.get("checked")
    try:
        features = get(PC+"stac/v1/search",collections="sentinel-2-l2a",bbox=BBOX,limit=30).json()["features"]
        candidates = sorted([(f["properties"]["datetime"][:10],f["id"]) for f in features
                             if "_T14SQE_" in f["id"] and f["properties"]["eo:cloud_cover"]<40],reverse=True)
        def read(pair):
            day,item = pair
            if any(r[0]==day for r in rows):
                return
            try:
                values,img = sample(item)
                if any(v is not None for v in values):
                    return [day,item,values],img
            except Exception as e:
                print("Scene unavailable",item,type(e).__name__)
        with ThreadPoolExecutor(3) as pool:
            for result in pool.map(read,candidates[:6]):
                if result:
                    row,img = result
                    if not rows or row[0]>rows[0][0]:
                        preview = img
                    rows.append(row)
                    rows.sort(reverse=True)
        checked = now
    except Exception as e:
        print("Catalog unavailable",type(e).__name__)
    data = report()
    models = {}
    for key,m in data["models"].items():
        if not m["history"]:
            continue
        models[key] = dict(n=m["n"],mae=m["mae"],series=[
            [str(r["target"]),round(r["forecast"],3),r["actual"]] for r in m["history"][-52:]])
    out = dict(updated=now,week=str(data["week"]),latest=data["latest"],models=models,
               meta=meta,tanks=TANKS,observations=rows[:14],image=preview,checked=checked)
    OUT.write_text(json.dumps(out,separators=(',',':')))
    print("Observations",len(rows),"metadata",meta)


if __name__=="__main__":
    update()
