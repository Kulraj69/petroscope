"""Conditional floating roof geometry from coarse optical pixels. Research only."""
from datetime import date, datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import cv2
import numpy as np
from hubs import HUBS, ROOT, PC, band, get

ARCHIVE=ROOT/'geometry'
EXCLUDE={808765928,808765929,808765930}


def month_end(day):
    return (day.replace(day=28)+timedelta(days=4)).replace(day=1)


def choose(hub,features):
    w,s,e,n=hub['bbox']
    selections={}
    for f in sorted(features,key=lambda f:f['properties']['eo:cloud_cover']):
        a,b,c,d=f['bbox']
        if a<=w and b<=s and c>=e and d>=n:
            selections.setdefault(f['properties']['datetime'][:7],f)
    return selections


def gap_estimate(pixels, along, across, radius, elevation):
    # For a circle, intersection of a chord with the sunward rim is sqrt(r²-u²).
    rim=np.sqrt(np.maximum(0,radius**2-across**2))
    near=rim-along
    far=rim+along
    side=np.abs(across)<.68*radius
    bright=pixels[side & (far>5) & (along<0)]
    if len(bright)<3 or np.median(bright)<90:
        return None
    reference=np.median(bright)
    sun=side & (near>=2) & (along>0)
    if sun.sum()<3:
        return None
    # A blurred edge is unresolved below one native pixel. Fit a parallel offset
    # to a half-contrast boundary, relative to illuminated roof pixels.
    dark=pixels<.65*reference
    offsets=np.arange(0,min(radius,24/np.tan(np.deg2rad(elevation)))+1)
    errors=((near[sun,None]<offsets)!=dark[sun,None]).mean(axis=0)
    width=float(np.median(offsets[errors==errors.min()]))
    if width<10 or errors.min()>.22 or np.mean(dark[sun])<.25 or np.mean(dark[sun])>.90:
        return None
    return width*np.tan(np.deg2rad(elevation))


def barrels(radius,gap,elevation,mapped):
    if not 0<gap<18:
        return None
    factor=np.pi*radius**2*6.28981
    delta=10*np.tan(np.deg2rad(elevation))
    lower,upper=(18,18) if mapped else (12,24)
    return [round(factor*max(0,lower-gap-delta)),round(factor*(18-gap)),
            round(factor*(upper-max(0,gap-delta)))]


def extract(name,item,p,im,scl):
    hub=HUBS[name]
    w,s,e,n=hub['bbox']
    rows,cols=im.shape[:2]
    mask=cv2.resize((np.isin(scl[:,:,0],[4,5]) & (scl[:,:,3]>0)).astype('uint8'),
                    (cols,rows),interpolation=cv2.INTER_NEAREST)
    elevation=float(p.get('view:sun_elevation') or 90-p['s2:mean_solar_zenith'])
    az=np.deg2rad(p.get('view:sun_azimuth') or p['s2:mean_solar_azimuth'])
    day=date.fromisoformat(p['datetime'][:10])
    generated=date.fromisoformat(p.get('s2:generation_time',datetime.strptime(item.split('_')[-1][:8],'%Y%m%d').date().isoformat())[:10])
    result=dict(day=str(day),item=item,elevation=round(elevation,2),azimuth=round(np.rad2deg(az),2),
                available=str(max(month_end(day),generated)+timedelta(days=2)),volumes={},contrast=None)
    contrasts=[]
    for osm,x,y,r,tag in hub['tanks']:
        if osm in EXCLUDE or tag=='?' or r<25:
            continue
        cx=(x-w)*cols/(e-w)
        cy=(n-y)*rows/(n-s)
        mx=111320*np.cos(np.radians(y))*(e-w)/cols
        my=111320*(n-s)/rows
        a,b=max(0,int(cx-r/mx)),max(0,int(cy-r/my))
        sub=im[b:int(cy+r/my)+1,a:int(cx+r/mx)+1]
        v=mask[b:b+len(sub),a:a+sub.shape[1]]
        j,i=np.indices(v.shape)
        east=(i+a+.5-cx)*mx
        north=(cy-b-j-.5)*my
        inside=east**2+north**2<=r*r
        ok=inside & (v>0) & (sub[:,:,3]>0)
        if ok.sum()<max(14,.9*inside.sum()):
            continue
        along=east*np.sin(az)+north*np.cos(az)
        across=east*np.cos(az)-north*np.sin(az)
        sun=ok & (along>0.2*r)
        away=ok & (along<-.2*r)
        if min(sun.sum(),away.sum())>=4:
            contrasts.append((sub[away,:3].mean()-sub[sun,:3].mean())/255)
        if not 10<elevation<61:
            continue
        gap=gap_estimate(sub[ok,:3].mean(axis=1),along[ok],across[ok],r,elevation)
        if gap is None:
            continue
        estimate=barrels(r,gap,elevation,name=='Fujairah')
        if estimate:
            result['volumes'][str(osm)]=[round(gap,2),*estimate]
    result["contrast"]=round(float(np.median(contrasts)),5) if contrasts else None
    return result


def refresh(name):
    path=ARCHIVE/(name+'.json')
    records=json.loads(path.read_text()) if path.exists() else []
    hub=HUBS[name]
    bb=','.join(map(str,hub['bbox']))
    now=datetime.now(timezone.utc).date()
    prior=(now.replace(day=1)-timedelta(days=1)).isoformat()[:7]
    if any(r['day'].startswith(prior) and not r.get('provisional') for r in records):
        return
    fs=get(PC+'stac/v1/search',collections='sentinel-2-l2a',bbox=bb,limit=100).json()['features']
    f=choose(hub,fs).get(prior)
    if not f:
        raise ValueError('No covered scene for '+name)
    item=f['id']
    row=extract(name,item,f['properties'],band(bb,item,'visual'),band(bb,item,'SCL'))
    row['available']=max(row['available'],str(now))
    records=[r for r in records if not r['day'].startswith(prior)]
    records.append(row)
    path.write_text(json.dumps(sorted(records,key=lambda r:r['day']),separators=(',',':')))


if __name__=='__main__':
    ARCHIVE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(refresh,HUBS))
