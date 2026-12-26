"""Sentinel-1 RTC VV tank contrast. A proxy, without a roof height assumption."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta,datetime,timezone
from pathlib import Path
from collections import Counter
import cv2
import numpy as np
from hubs import ROOT,HUBS,PC,get
from app import load
from upgrade import calibration

ARCH=ROOT/'sar'


def catalog(name):
    box=','.join(map(str,HUBS[name]['bbox']))
    return get(PC+'stac/v1/search',collections='sentinel-1-rtc',bbox=box,limit=500,datetime='2023-01-01T00:00:00Z/..').json()['features']


def pixels(name,item):
    box=','.join(map(str,HUBS[name]['bbox']))
    r=get(PC+'data/v1/item/bbox/'+box+'.png',collection='sentinel-1-rtc',item=item,assets='vv',rescale='0,3')
    return cv2.imdecode(np.frombuffer(r.content,np.uint8),-1)

TRACK=dict(Cushing=34,Houston=143,Rotterdam=161,Fujairah=166,Singapore=171)


def measure(hub,image):
    if image is None or image.ndim!=3 or image.shape[2]!=4 or not np.array_equal(image[:,:,0],image[:,:,2]):
        raise ValueError('Expected gray VV plus mask')
    h,w=image.shape[:2]
    west,south,east,north=hub['bbox']
    values=[]
    for _,lon,lat,r,_ in hub['tanks']:
        if r<25:
            continue
        px=(east-west)*111320*np.cos(np.radians(lat))/w
        py=(north-south)*111320/h
        x=(lon-west)*w/(east-west)
        y=(north-lat)*h/(north-south)
        a,b=max(0,int(x-2*r/px)),max(0,int(y-2*r/py))
        cut=image[b:int(y+2*r/py)+1,a:int(x+2*r/px)+1]
        j,i=np.indices(cut.shape[:2])
        dist=((a+i+.5-x)*px)**2+((b+j+.5-y)*py)**2
        inner=dist<r*r
        outer=(dist>(1.3*r)**2)&(dist<(1.8*r)**2)
        if inner.sum()<12 or outer.sum()<12 or cut[inner|outer,3].min()==0:
            continue
        values.append(float(np.log((1+cut[inner,0].mean())/(1+cut[outer,0].mean()))))
    if len(values)<5:
        raise ValueError('Insufficient valid samples')
    return round(float(np.median(values)),6),len(values)


def extract(task):
    name,f=task
    p=f['properties']
    day=p['datetime'][:10]
    try:
        signal,n=measure(HUBS[name],pixels(name,f['id']))
        ready=max(date.fromisoformat(day)+timedelta(days=4),date.fromisoformat(p.get('s1:processing_datetime',day)[:10])+timedelta(days=1))
        return dict(day=day,item=f['id'],available=str(ready),contrast=signal,tanks=n,orbit=TRACK[name])
    except Exception as e:
        print(name,day,str(e)[:70],flush=True)


def collect(cache=None):
    ARCH.mkdir(exist_ok=True)
    failed=[]
    with ThreadPoolExecutor(12) as pool:
        for name in HUBS:
            path=ARCH/(name+'.json')
            rows=json.loads(path.read_text()) if path.exists() else []
            known={r['day'][:7] for r in rows}
            choices={}
            data=json.loads((cache/name).read_text()) if cache else catalog(name)
            for f in sorted(data,key=lambda f:f['properties']['datetime']):
                p=f['properties']
                if p['sat:relative_orbit']==TRACK[name] and 'vv' in f['assets'] and p['datetime'][:7] not in known:
                    choices.setdefault(p['datetime'][:7],f)
            for r in pool.map(extract,[(name,f) for f in choices.values()]):
                if r:
                    rows.append(r)
                else:
                    failed.append(name)
            print(name,len(rows),flush=True)
            path.write_text(json.dumps(sorted(rows,key=lambda r:r['day']),separators=(',',':')))
    if failed:
        raise RuntimeError('Some radar downloads failed. Retry to fill gaps.')


def features(rows,cutoff):
    known=[r for r in rows if r["available"]<=str(cutoff)]
    if len(known)<2 or (cutoff-date.fromisoformat(known[-1]['day'])).days>55:
        return None
    return known[-1]['contrast']-known[-2]['contrast']


def adjust(training,x):
    # No intercept. A flat radar signal yields the original daily forecast.
    a=np.array([r[1] for r in training])
    b=np.array([r[2] for r in training])
    scale=np.maximum(a.std(axis=0),.001)
    z=a/scale
    beta=np.linalg.solve(z.T@z+100*np.eye(len(x)),z.T@b)
    return float(np.dot(np.asarray(x)/scale,beta))


def replay(history,archive):
    past=[]
    scores=[]
    for target,day,base,actual,_ in history:
        origin=date.fromisoformat(target)-timedelta(days=14)
        x=[features(rows,origin+timedelta(days=6)) for rows in archive.values()]
        if None in x:
            continue
        train=[r for r in past if r[0]<=origin]
        if len(train)>=26:
            pred=base+adjust(train,x)
            scores.append([target,base,round(pred,6),actual,len(train)])
        past.append((date.fromisoformat(target),x,actual-base))
    return scores


def report():
    archive={k:json.loads((ARCH/(k+'.json')).read_text()) for k in TRACK}
    dates,y=load()
    cal=calibration(dates,y,archive['Cushing'])
    audit=json.loads((ROOT/'volume.json').read_text())['audit']
    scores=replay(audit['history'],archive)
    def metrics(rows):
        return {'weeks':len(rows),'mae':[round(float(np.mean([abs(r[i]-r[3]) for r in rows])),4) for i in (1,2)] if rows else None}
    summary=dict(all=metrics(scores),recent=metrics([r for r in scores if r[0]>='2026']),history=scores,
                 calibration=cal,hubs={})
    for k,rows in archive.items():
        summary['hubs'][k]=dict(latest=rows[-1],series=[[r['day'],r['contrast']] for r in rows])
    dest=ROOT/'radar.json'
    dest.write_text(json.dumps(summary,allow_nan=False,separators=(',',':')))
    print(summary['all'],summary['recent'],cal['n'],cal['mae'])


if __name__=='__main__':
    collect()
    report()
