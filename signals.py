"""Run an EIA challenger independently of the original weekly estimates."""
import csv
import json
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from app import load, forecast
from refresh import series

CODES = ['WCESTUS1','WCRFPUS2','WCRIMUS2','WCREXUS2','WCRRIUS2','WPULEUS3','RBRTE']


def features(y, raw):
    stock, output, imports, exports, runs, utilization, brent = raw.T
    changes = np.diff(raw[:,:6],axis=0,prepend=np.full((1,6),np.nan))
    spread = brent-y[:,0]
    balance = (output+imports-exports-runs)/1000
    return np.column_stack((changes,spread,balance))


def generate(fetch=series):
    dates,y = load()
    with ThreadPoolExecutor(4) as pool:
        sources = list(pool.map(fetch,CODES))
    raw = np.array([[s.get(day,np.nan) for s in sources] for day in dates])
    if not np.isfinite(raw[-2:]).all():
        raise ValueError("Latest two weeks incomplete. No new challenger issued.")
    x = features(y,raw)
    archive = Path("runs")/str(dates[-1])
    archive.mkdir(parents=True,exist_ok=True)
    issued = datetime.now(timezone.utc).isoformat()
    rows, replay = [], {}
    for name,col,h in [('WTI',0,2),('Stocks',1,1)]:
        original = forecast(dates,y,col,h)
        challenger = forecast(dates,y,col,h,x)
        by_date = {r['origin']:r for r in original['history']}
        scored = [r for r in challenger['history'] if r['actual'] is not None]
        last = challenger['history'][-1]
        if last['origin']!=dates[-1] or not scored:
            raise ValueError('Insufficient coverage')
        replay[name] = dict(n=len(scored), challenger=challenger['mae']['forecast'],
            original=np.mean([abs(by_date[r['origin']]['forecast']-r['actual']) for r in scored]),
            baseline=challenger['mae']['base'])
        rows.append(dict(series=name+' extended',issued=issued,**last))
    with open('monitoring/signals.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['week',*CODES])
        for d,values in zip(dates,raw):
            writer.writerow([d,*[v if np.isfinite(v) else '' for v in values]])
    Path('monitoring/replay.json').write_text(json.dumps(dict(week=str(dates[-1]),scores=replay),indent=2))
    path = archive/'extended.json'
    if not path.exists():
        with path.open('x') as f:
            json.dump(rows,f,default=str,indent=2)


if __name__=='__main__':
    generate()
