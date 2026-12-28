"""Walk-forward WTI residual tests and dated physical market indicators."""
import csv
import io
import json
import sys
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from statistics import mean
import httpx
import numpy as np

ROOT=Path('monitoring')
URL='https://hub.arcgis.com/api/v3/datasets/3da2b9ca97684916b75c4013f95d18ab_0/downloads/data?format=csv&spatialRefId=4326&where=1%3D1'
LANES=['Strait of Hormuz','Bab el-Mandeb Strait','Suez Canal','Malacca Strait']
DAY=timedelta(days=1)


def routes(raw):
    result={k:{} for k in LANES}
    for r in csv.DictReader(io.StringIO(raw.lstrip('\ufeff'))):
        name=r['portname']
        if name not in result or not r['n_tanker'] or not r['capacity_tanker']:
            continue
        d=date.fromisoformat(r['date'][:10].replace('/','-'))
        if d in result[name]:
            raise ValueError('Duplicate transit date')
        result[name][d]=[int(r['n_tanker']),int(float(r['capacity_tanker']))]
    return result


def window(data,end):
    rows=[data.get(end-i*DAY) for i in range(35)]
    if None in rows:
        raise ValueError('Incomplete transit history')
    total=sum(x[0] for x in rows[:7])
    prior=sum(x[0] for x in rows[7:])/4
    return [total,prior,sum(x[1] for x in rows[:7]),round(total/prior-1,4) if prior else None]


def curve(now,read):
    quotes=[]
    for step in range(2 if now.day>=26 else 1,5):
        yr,m=divmod(now.year*12+now.month-1+step,12)
        code='CL'+'FGHJKMNQUVXZ'[m]+str(yr)
        q=read(code)
        if q.get('name')!=code:
            raise ValueError('Unverified contract')
        if str(q['expiration'])<=now.strftime('%Y%m%d'):
            continue
        quotes.append(q)
        if len(quotes)==2:
            break
    a,b=quotes
    day=datetime.fromtimestamp(a['time'],timezone.utc).date()
    if a['time']!=b['time'] or not 0<=(now-day).days<=5:
        raise ValueError('Mismatched or stale quotes')
    return dict(day=str(day),contracts=[a['name'],b['name']],spread=round(a['close']-b['close'],3))


def inputs(origin,weekly,lanes):
    # EIA week ending on origin. PortWatch gets an additional reporting buffer.
    current,prev=weekly[origin],weekly[origin-7*DAY]
    ref=[(current[0]-prev[0])/1000,(current[1]-prev[1])/5]
    w=[window(lanes[k],origin-8*DAY) for k in LANES]
    ship=[r[3] for r in w]
    if None in ship:
        raise ValueError('Missing prior volume')
    return {'Refining':ref,'Tankers':ship,'Disruption':[max(0,-x-.25) for x in ship]}


def predict(origin,base,x,past):
    train=[r for r in past if r[0]<=origin][-52:]
    if len(train)<20:
        return None
    values={'Daily':base}
    for k,v in x.items():
        a=np.array([r[1][k] for r in train])
        b=np.array([r[2]-r[3]['Daily'] for r in train])
        scale=np.maximum(a.std(axis=0),.05)
        z=a/scale
        coef=np.linalg.solve(z.T@z+80*np.eye(len(v)),z.T@b)
        values[k]=base+float((np.array(v)/scale)@coef)
    recent=[r for r in train if 'Adaptive' in r[3]][-26:]
    weights={k:1/(1+mean(abs(r[2]-r[3][k]) for r in recent)) if recent else 1 for k in values}
    values['Adaptive']=sum(weights[k]*v for k,v in values.items())/sum(weights.values())
    return {k:round(v,5) for k,v in values.items()}


def replay(history,weekly,lanes):
    past=[]
    for target,_,base,actual,_ in history:
        day=date.fromisoformat(target)
        origin=day-14*DAY
        try:
            x=inputs(origin,weekly,lanes)
        except (KeyError,ValueError):
            continue
        models=predict(origin,base,x,past)
        past.append((day,x,actual,models or {'Daily':base}))
    scored=[r for r in past if 'Adaptive' in r[3]]
    if not scored:
        raise ValueError('No eligible comparisons')
    scores={k:round(mean(abs(a-m[k]) for _,_,a,m in scored),4) for k in scored[0][3]}
    return past,scores,[[str(t),a,m] for t,_,a,m in scored]


def run(raw,read,issue=False):
    now=datetime.now(timezone.utc)
    lanes=routes(raw)
    end=min(max(d) for d in lanes.values())
    weekly={date.fromisoformat(r['week']):[float(r['WCRRIUS2']),float(r['WPULEUS3'])]
            for r in csv.DictReader((ROOT/'signals.csv').read_text().splitlines())}
    report=json.loads((ROOT/'volume.json').read_text())
    past,scores,rows=replay(report['audit']['history'],weekly,lanes)
    last=max(weekly)
    output=dict(checked=now.isoformat(),through=str(end),lanes={k:window(v,end) for k,v in lanes.items()},
                refinery=[str(last),*weekly[last],*weekly[last-7*DAY]],scores=scores,rows=rows)
    delta=np.array([abs(m['Daily']-a)-abs(m['Adaptive']-a) for _,a,m in rows])
    starts=np.random.default_rng(42).integers(len(rows),size=(5000,(len(rows)+7)//8,1))
    sample=(starts+np.arange(8)).reshape(5000,-1)[:,:len(rows)]%len(rows)
    output['gain95']=np.quantile(delta[sample].mean(axis=1),[.025,.975]).round(4).tolist()
    output['wins']=int((delta>0).sum())
    try:
        output['curve']=curve(now.date(),read)
    except (ValueError,KeyError,TypeError,httpx.HTTPError) as exc:
        print('Curve unavailable',type(exc).__name__)
        output['curve']=None
    dest=ROOT/'flows.json'
    if dest.exists() and json.loads(dest.read_text())['through']>str(end):
        raise ValueError('Regressing transit archive')
    temp=dest.with_suffix('.tmp')
    temp.write_text(json.dumps(output,allow_nan=False))
    temp.replace(dest)
    print(end,output['curve'],len(rows),scores)
    origin=date.fromisoformat(report['latest']['origin'])
    folder=Path('runs')/str(origin)
    archive=folder/'adaptive.json'
    if issue and origin+6*DAY<=now.date()<origin+10*DAY and (folder/'anchor.json').exists() and not archive.exists():
        anchor=json.loads((folder/'anchor.json').read_text())[0]
        forecasts=predict(origin,anchor['forecast'],inputs(origin,weekly,lanes),past)
        if forecasts:
            row=dict(series='WTI adaptive',origin=str(origin),issued=now.isoformat(),target=anchor['target'],
                     forecast=forecasts['Adaptive'],base=anchor['base'],daily=anchor['forecast'],actual=None)
            with archive.open('x') as f:
                json.dump([row],f,indent=2)


def fetch(url):
    response=httpx.get(url,follow_redirects=True,timeout=90)
    response.raise_for_status()
    return response


if __name__=='__main__':
    run(fetch(URL).content.decode('utf-8-sig'),lambda code:fetch(
        'https://scanner.tradingview.com/symbol?symbol=NYMEX%3A'+code+'&fields=close%2Cexpiration%2Cname%2Cupdate_mode%2Ctime').json(),'--issue' in sys.argv)
