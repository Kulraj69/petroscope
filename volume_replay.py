"""Compare matched, rolling WTI estimates. Never overwrite issued predictions."""
from datetime import timedelta,date,datetime,timezone
from pathlib import Path
import sys
import csv,json
import numpy as np
from app import load,forecast
from volume import ARCHIVE,ROOT,HUBS


def summarize(name,records):
    radii={str(t[0]):t[3] for t in HUBS[name]['tanks']}
    out=[]
    for row in records:
        v=row['volumes']
        totals=[sum(r[i] for r in v.values()) for i in (1,2,3)]
        cap=sum(np.pi*radii[k]**2*18*6.28981 for k in v)
        out.append(dict(day=row['day'],available=row['available'],contrast=row['contrast'],
                        provisional=row.get('provisional',False),count=len(v),range=totals if v else None,
                        fraction=totals[1]/cap if cap else None))
    return sorted(out,key=lambda r:r['day'])


def inputs(days,hubs):
    contrast=np.zeros((len(days),len(hubs)))
    volume=np.zeros_like(contrast)
    support=np.zeros_like(contrast)
    for j,records in enumerate(hubs.values()):
        for i,d in enumerate(days):
            cutoff=d+timedelta(days=6)
            known=[r for r in records if not r.get('provisional') and r['available']<=str(cutoff)
                   and 0<=(cutoff-date.fromisoformat(r['day'])).days<=62]
            for key,array in [('fraction',volume),('contrast',contrast)]:
                usable=[r[key] for r in known if r[key] is not None]
                if usable:
                    array[i,j]=usable[-1]-(.5 if key=='fraction' else 0)
                    if key=='fraction':
                        support[i,j]=1
    return contrast,volume,support


def run():
    dates,y=load()
    hubs={k:summarize(k,json.loads((ARCHIVE/(k+'.json')).read_text())) for k in HUBS}
    contrast,volume,support=inputs(dates,hubs)
    panels={'original':None,'optical':contrast,'geometry':volume,'coverage':support}
    rows={}
    for model,panel in panels.items():
        for r in forecast(dates,y,0,2,panel)['history']:
            if r['target'].year<2025:
                continue
            i=dates.index(r['origin'])
            row=rows.setdefault(r['target'],dict(target=str(r['target']),origin=str(r['origin']),
                actual=r['actual'],carry=r['base'],geometry_hubs=int(sum(support[i]))))
            row[model]=r['forecast']
    completed=[r for r in rows.values() if r['actual'] is not None]
    def stats(sample):
        result={'weeks':len(sample)}
        for k in ['carry',*panels]:
            errors=[abs(r[k]-r['actual']) for r in sample]
            result[k]=round(float(np.mean(errors)),4) if errors else None
        return result
    with (ROOT/'volume_replay.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=next(iter(rows.values())).keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows.values())
    # Moving-block bootstrap on paired errors, to retain serial dependence.
    delta=np.array([abs(r['actual']-r['original'])-abs(r['actual']-r['geometry']) for r in completed])
    indices=np.random.default_rng(42).integers(0,len(delta),size=(3000,(len(delta)+7)//8,1))
    sample=(indices+np.arange(8)).reshape(3000,-1)[:,:len(delta)]%len(delta)
    interval=np.quantile(delta[sample].mean(axis=1),[.025,.975]).round(4).tolist()
    result=dict(years={str(yr):stats([r for r in completed if r['target'][:4]==str(yr)]) for yr in range(2025,dates[-1].year+1)},gain_interval=interval,through=str(dates[-1]),scores=stats(completed),
                supported=stats([r for r in completed if r['geometry_hubs']]),
                latest=list(rows.values())[-1],hubs={})
    for k,rr in hubs.items():
        accepted=[r for r in rr if r['count']]
        result['hubs'][k]=dict(scenes=len(rr),readings=sum(r['count'] for r in rr),
            accepted=len(accepted),optical=sum(r['contrast'] is not None for r in rr),
            last=accepted[-1] if accepted else None)
    (ROOT/'volume.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    if '--issue' in sys.argv:
        last=result['latest']
        folder=Path('runs')/last['origin']
        file=folder/'satellite.json'
        now=datetime.now(timezone.utc)
        if (folder/'issued.json').exists() and not file.exists() and now.date()<date.fromisoformat(last['target'])-timedelta(days=4):
            pending=[dict(series='WTI '+model,issued=now.isoformat(),origin=last['origin'],
                          target=last['target'],base=last['carry'],forecast=last[model],actual=None,
                          geometry_hubs=last['geometry_hubs'])
                     for model in ['geometry','optical'] if model!='geometry' or last['geometry_hubs']]
            with file.open('x') as f:
                json.dump(pending,f,indent=2)
    print(result['scores'],result['supported'])


if __name__=='__main__':
    run()
