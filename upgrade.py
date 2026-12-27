"""Point-in-time proxy diagnostics and a lagged daily WTI challenger."""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import numpy as np
from app import load
from uncertainty import assess, band
from refresh import series

ROOT=Path('monitoring')


def calibration(dates,y,scenes):
    # Compare scene-day contrast with the closest EIA stock week, ex post.
    pairs=[]
    for r in sorted(scenes,key=lambda r:r['day']):
        if r.get('provisional') or r['contrast'] is None:
            continue
        day=date.fromisoformat(r['day'])
        i=min(range(len(dates)),key=lambda i:abs(dates[i]-day))
        if abs((dates[i]-day).days)<=3:
            pairs.append([r['day'],r['contrast'],str(dates[i]),float(y[i,1]),r['available']])
    errors=[]
    for day,x,week,stock,_ in pairs:
        past=[p for p in pairs if p[4]<day and p[2]<week]
        if len(past)<12:
            continue
        a,b=np.polyfit([p[1] for p in past],[p[3] for p in past],1)
        errors.append([abs(a*x+b-stock),abs(past[-1][3]-stock)])
    return dict(pairs=pairs,n=len(errors),mae=np.mean(errors,axis=0).round(3).tolist() if errors else None)


def anchor(daily,origin):
    # Monday close or earlier for the following Thursday issue.
    eligible=[d for d in daily if 0<=(origin+timedelta(days=3)-d).days<=4]
    if eligible:
        d=max(eligible)
        return str(d),daily[d]


def run(daily,issue=False):
    dates,y=load()
    scenes=json.loads((ROOT/'geometry/Cushing.json').read_text())
    cal=calibration(dates,y,scenes)
    report=json.loads((ROOT/'volume.json').read_text())
    if report['latest']['origin']!=str(dates[-1]):
        raise ValueError('Stale replay')
    rows=[]
    for i,d in enumerate(dates[:-2]):
        point=anchor(daily,d)
        if dates[i+2].year>=2025 and point:
            actual=y[i+2,0]
            rows.append([str(dates[i+2]),point[0],point[1],actual,y[i,0]])
    def metrics(sample):
        return dict(n=len(sample),mae=[round(float(np.mean([abs(r[j]-r[3]) for r in sample])),4) for j in [2,4]] if sample else None)
    point=anchor(daily,dates[-1])
    report['audit']=dict(calibration=cal,uncertainty=assess(rows),history=rows,all=metrics(rows),
        recent=metrics([r for r in rows if r[0]>='2026']),anchor=point,
        imagery=json.loads((ROOT/'references.json').read_text()))
    temp=ROOT/'volume.tmp'
    temp.write_text(json.dumps(report,allow_nan=False))
    temp.replace(ROOT/'volume.json')
    last=report['latest']
    now=datetime.now(timezone.utc)
    folder=Path('runs')/last['origin']
    out=folder/'anchor.json'
    if (issue and point and (folder/'issued.json').exists() and not out.exists()
        and dates[-1]+timedelta(days=6)<=now.date()<date.fromisoformat(last['target'])-timedelta(days=4)):
        row=dict(series='WTI lagged daily',issued=now.isoformat(),origin=last['origin'],
                 target=last['target'],base=last['carry'],forecast=point[1],actual=None,price_day=point[0],interval=band(rows,last['origin'],point[1]))
        with out.open('x') as f:
            json.dump([row],f,indent=2)
    print(report['audit']['all'],report['audit']['recent'],point,cal['n'],cal['mae'])


if __name__=='__main__':
    run(series('RWTC',frequency='d'),True)
