"""Score dated forecasts against the first matching observation we collect."""
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import json
from app import load


def score(row, observations, frozen, now):
    r = dict(row)
    kind = r['series'].split()[0]
    target = r['target']
    key = kind+' '+target
    if datetime.fromisoformat(r['issued']).astimezone(timezone.utc).date().isoformat()>=target:
        r['status']='Late'
        return r
    if target in observations:
        value = observations[target][{'WTI':0,'Stocks':1}[kind]]
        frozen.setdefault(key,dict(value=float(value),seen=now))
    if key not in frozen:
        r['status']='Pending'
        return r
    v = frozen[key]['value']
    a,b = abs(v-r['forecast']),abs(v-r['base'])
    r.update(actual=v,seen=frozen[key]['seen'],error=a,base_error=b,
             status='Win' if a<b else 'Loss' if a>b else 'Tie')
    return r


def fmt(value):
    return '—' if value is None else f'{value:.3f}'


def publish():
    dates,y=load()
    observations=dict(zip(map(str,dates),y))
    now=datetime.now(timezone.utc).isoformat()
    output=Path('monitoring/outcomes.json')
    frozen=json.loads(output.read_text())['first_seen'] if output.exists() else {}
    rows=[]
    for folder in sorted(Path('runs').iterdir(),reverse=True):
        for file in ['issued.json','extended.json','satellite.json','anchor.json']:
            path=folder/file
            if path.exists():
                rows.extend(score(r,observations,frozen,now) for r in json.loads(path.read_text()))
    output.write_text(json.dumps(dict(first_seen=frozen,forecasts=rows),indent=2))
    lines=['# PETROSCOPE | Forecast record','',
           '[2025 historical replay](research/README.md) · [Weekly predictions](research/2025.csv)','',
           f'Latest joint EIA week **{dates[-1]}** · [Machine-readable record](monitoring/outcomes.json) · [Archived issues](runs)','',
           'WTI is the weekly average in USD per barrel. Stocks are Cushing ending inventory in million barrels. Lower mean absolute error (MAE) wins.','',
           '## Forward results','',
           '| Model | Scored | Pending | Wins | Ties | Losses | MAE | Carry-forward MAE |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name in sorted(set(r['series'] for r in rows)):
        group=[r for r in rows if r['series']==name]
        done=[r for r in group if 'error' in r]
        counts=[sum(r['status']==s for r in group) for s in ['Pending','Win','Tie','Loss']]
        metrics=[fmt(mean(r[k] for r in done) if done else None) for k in ['error','base_error']]
        lines.append('| '+' | '.join(map(str,[name,len(done),*counts,*metrics]))+' |')
    lines+=['','## All forecasts','',
            '| Target week ending | Model | Issued UTC | Forecast | Carry-forward | Actual | Absolute error | Result |',
            '|---|---|---|---:|---:|---:|---:|---|']
    for r in sorted(rows,key=lambda r:r['target'],reverse=True):
        lines.append('| '+' | '.join([r['target'],r['series'],r['issued'][:16].replace('T',' '),
                     fmt(r['forecast']),fmt(r['base']),fmt(r.get('actual')),fmt(r.get('error')),r['status']])+' |')
    lines+=['','A win means smaller absolute error than carrying the last reported value forward. Forecasts issued on or after the target Friday UTC are marked late and excluded. Pending means the target has no matching EIA row yet. The first value seen in the joint weekly file is frozen even if revised later. This may differ from the initial EIA release.','']
    replay=Path('monitoring/replay.json')
    if replay.exists():
        data=json.loads(replay.read_text())
        lines+=['## Historical replay through '+data['week'],'',
                'Revised data, matched dates. These results are separate from the forward record.','',
                '| Target | Weeks | Original MAE | Extended MAE | Carry-forward MAE |','|---|---:|---:|---:|---:|']
        for k,v in data['scores'].items():
            lines.append(f"| {k} | {v['n']} | {fmt(v['original'])} | {fmt(v['challenger'])} | {fmt(v['baseline'])} |")
    Path('RESULTS.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    publish()
