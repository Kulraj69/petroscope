"""Cloud-screened optical observations from the public Sentinel-2 archive."""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
from pathlib import Path
import cv2
import numpy as np
from monitor import PC,get

ROOT=Path('monitoring')
HUBS=json.loads((ROOT/'registry.json').read_text())


def sample(hub,image,scl):
    h,w=image.shape[:2]
    valid=cv2.resize((np.isin(scl[:,:,0],[4,5]) & (scl[:,:,3]>0)).astype('uint8'),
                     (w,h),interpolation=cv2.INTER_NEAREST)
    west,south,east,north=hub['bbox']
    readings=[]
    for _,lon,lat,r,_ in hub['tanks']:
        x=(lon-west)/(east-west)*w
        y=(north-lat)/(north-south)*h
        ry=r/111320/(north-south)*h
        rx=r/111320/np.cos(np.radians(lat))/(east-west)*w
        a,b=max(0,int(x-rx)),max(0,int(y-ry))
        img=image[b:int(y+ry)+1,a:int(x+rx)+1]
        v=valid[b:int(y+ry)+1,a:int(x+rx)+1]
        j,i=np.indices(img.shape[:2])
        roi=((j+b+.5-y)/ry)**2+((i+a+.5-x)/rx)**2<=1
        ok=roi & (v>0) & (img[:,:,3]>0)
        readings.append(round(float(img[ok,:3].mean())) if ok.sum()>=max(5,.8*roi.sum()) else None)
    return readings


def band(bb,item,name):
    r=get(PC+'data/v1/item/bbox/'+bb+'.png',collection='sentinel-2-l2a',item=item,assets=name)
    a=cv2.imdecode(np.frombuffer(r.content,np.uint8),-1)
    if a is None or a.ndim!=3 or a.shape[2]!=4:
        raise ValueError('Missing pixel mask')
    return a


def collect(name,features=None):
    hub=HUBS[name]
    bb=','.join(map(str,hub['bbox']))
    folder=ROOT/'hubs'
    folder.mkdir(exist_ok=True)
    path=folder/(name+'.json')
    data=json.loads(path.read_text()) if path.exists() else {'rows':[]}
    if features is None:
        features=get(PC+'stac/v1/search',collections='sentinel-2-l2a',bbox=bb,limit=100).json()['features']
    choices={}
    for f in sorted(features,key=lambda f:f['properties']['eo:cloud_cover']):
        p=f['properties']
        a,b,c,d=f['bbox']
        w,s,e,n=hub['bbox']
        if a<=w and b<=s and c>=e and d>=n and p['eo:cloud_cover']<100:
            choices.setdefault(p['datetime'][:10],f['id'])
    first=max((r[0] for r in data['rows']),default='')
    attempts=errors=0
    for day in sorted(choices,reverse=True):
        if (day<=first and len(data['rows'])>=3) or attempts>=(6 if first else 14):
            break
        if any(r[0]==day for r in data['rows']):
            continue
        attempts+=1
        item=choices[day]
        try:
            scl=band(bb,item,'SCL')
            if not np.isin(scl[:,:,0],[4,5]).any():
                continue
            im=band(bb,item,'visual')
            values=sample(hub,im,scl)
            count=sum(v is not None for v in values)
            print(name,day,count,flush=True)
            if count<.1*len(values):
                continue
            data['rows'].append([day,item,values])
            data['rows'].sort(reverse=True)
            if day==data['rows'][0][0]:
                data['image']=base64.b64encode(cv2.imencode('.jpg',im[:,:,:3],[cv2.IMWRITE_JPEG_QUALITY,87])[1]).decode()
        except Exception as exc:
            print(name,day,str(exc)[:155],flush=True)
            errors+=1
    if not data['rows'] or (attempts and errors==attempts):
        raise ValueError(name+' no successful observations')
    data['rows']=data['rows'][:14]
    data['checked']=datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(data,separators=(',',':')))


if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(collect,HUBS))
