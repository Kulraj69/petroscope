"""Private, one-way join between local optical observations and public Brent trials."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean, median
import time
from urllib.request import urlopen

URL = 'https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/energy-ledger.json'
VERSION = 'atlas-optical-v1'
WARMUP = 12


def require(condition, message):
    if not condition:
        raise ValueError(message)


def feature(snapshot, now):
    today = datetime.fromtimestamp(now,timezone.utc).date()
    checked = datetime.fromisoformat(snapshot['checked']).timestamp()
    require(0 <= now-checked <= 48*3600, 'Catalog check overdue')
    rows = sorted(snapshot['observations'],key=lambda r:r[0],reverse=True)
    valid = {}
    for day, name, pixels in rows:
        age = (today-date.fromisoformat(day)).days
        if 0 <= age <= 30 and len(pixels)==19 and day not in valid and '_T14SQE_' in name:
            valid[day] = pixels
    for day, values in valid.items():
        if (today-date.fromisoformat(day)).days > 10:
            break
        for prior, old in valid.items():
            spacing = (date.fromisoformat(day)-date.fromisoformat(prior)).days
            if not 2 <= spacing <= 14:
                continue
            pairs = [(x,y) for x,y in zip(values,old) if all(type(v) in (float,int)
                     and math.isfinite(v) and 0<=v<=255 for v in (x,y))]
            if len(pairs) >= 10:
                return dict(latest=day, prior=prior, covered=len(pairs),
                            change=median(abs(x-y) for x,y in pairs), checked=int(checked))
    raise ValueError('No recent matched scene pair')


def update(state, public, snapshot, now):
    require(state['version']==VERSION and state.get('checked',0)<=now, 'Invalid local state')
    require(public['version']=='energy-v1' and 0<=now-public['checked']<=36*3600,
            'Stale or incompatible public ledger')
    rows = state['rows']
    atlas = {r['target']:r for r in public['arms']['storage']['rows']}
    today = datetime.fromtimestamp(now,timezone.utc).date()
    for row in rows:
        ref = atlas.get(row['target'])
        require(ref and ref['candidate']==row['storage'] and ref['evidence']==row['evidence'],
                'Reference changed or missing')
        if 'y' not in row and 'y' in ref:
            require(ref['y'] in (0,1) and row['issued']<ref['resolved']<=now,'Invalid outcome')
            row.update(y=ref['y'], actual=ref['actual'], resolved=ref['resolved'])
    state.update(checked=now, status='Waiting for another eligible issue')
    seen = {r['target'] for r in rows}
    for target, ref in atlas.items():
        start = date.fromisoformat(ref['start'])
        if target in seen or start<=today or 'y' in ref or ref.get('expired'):
            continue
        require(ref['issued']<=public['checked'] and 0<=ref['candidate']<=1
                and date.fromisoformat(target)>start,'Invalid reference')
        try:
            obs = feature(snapshot, now)
        except (KeyError, TypeError, ValueError, OverflowError):
            state['status']='Waiting for two recent scenes with at least ten shared footprints'
            continue
        past = [r for r in rows if 'y' in r and r['resolved']<=now]
        trial = dict(target=target, start=ref['start'], issued=now, storage=ref['candidate'],
                     primary=ref['control'], evidence=ref['evidence'], optical=obs, training=len(past))
        if len(past)>=WARMUP:
            near = sorted(past,key=lambda r:abs(r['optical']['change']-obs['change']))[:8]
            # Shrink the local residual toward zero with eight zero-residual pseudo-observations.
            delta = sum(r['y']-r['storage'] for r in near)/(8+len(near))
            trial['augmented'] = min(1.,max(0.,trial['storage']+delta))
            trial['neighbors'] = [r['target'] for r in near]
        rows.append(trial)
        state['status']='Locked a paired prediction' if 'augmented' in trial else 'Collecting optical examples'
    done = [r for r in rows if 'y' in r]
    pairs = [r for r in done if 'augmented' in r]
    state['score'] = dict(resolved=len(done), warmup=WARMUP, pairs=len(pairs),
                          brier={k:fmean((r[k]-r['y'])**2 for r in pairs) if pairs else None
                                 for k in ('primary','storage','augmented')})
    return state


def run(folder):
    path = folder/'atlas-optical.json'
    state = json.loads(path.read_text()) if path.exists() else dict(version=VERSION,rows=[])
    with urlopen(URL,timeout=40) as response:
        raw = response.read(5_000_001)
    require(len(raw)<=5_000_000,'Oversized reference')
    snapshot = json.loads((folder/'current.json').read_text())
    update(state,json.loads(raw),snapshot,int(time.time()))
    state['public_digest'] = sha256(raw).hexdigest()
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,allow_nan=False,indent=2,sort_keys=True)+'\n')
    tmp.replace(path)
    print(state['status'],state['score'])


if __name__=='__main__':
    run(Path('monitoring'))
