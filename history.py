"""Build the common Friday panel and replay both forecasters."""
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
from statistics import mean
import sys
import numpy as np
from refresh import series
from signals import CODES,features
from app import forecast

ROOT=Path("research")
KEYS=['RWTC','W_EPC0_SAX_YCUOK_MBBL',*CODES]


def collect():
    with ThreadPoolExecutor(5) as pool:
        sources=list(pool.map(series,KEYS))
    start=max(min(s) for s in sources)
    end=min(min(max(s) for s in sources),date(2025,12,31))
    days=[start+timedelta(days=i) for i in range(0,(end-start).days+1,7)]
    for code,s in zip(KEYS,sources):
        print(code,min(s),max(s),sum(d not in s for d in days))
    if not days or days[-1]!=date(2025,12,26) or start.weekday()!=4:
        raise ValueError("Check source dates")
    with (ROOT/'training.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['week',*KEYS])
        for d in days:
            w.writerow([d,*[s.get(d,'') for s in sources]])


def replay():
    with (ROOT/'training.csv').open() as f:
        reader=csv.reader(f)
        if next(reader)!=['week',*KEYS]:
            raise ValueError("Unexpected columns")
        rows=list(reader)
    dates=[date.fromisoformat(r[0]) for r in rows]
    if any((b-a).days!=7 for a,b in zip(dates,dates[1:])):
        raise ValueError("Nonweekly input")
    raw=np.array([[float(v) if v else np.nan for v in r[1:]] for r in rows])
    y=raw[:,:2]/[1,1000]
    x=features(y,raw[:,2:])
    summary=['# 2025 weekly forecast replay','',
        '[All estimates and actuals](2025.csv) · [Nine EIA series](training.csv)','',
        f'{len(rows)} Fridays from {dates[0]} through {dates[-1]}. '
        f'{np.isfinite(raw).all(axis=1).sum()} complete weeks. '
        'WTI is missing on 2005-02-11 and 2006-09-15. Rows requiring a missing input or label are skipped.','',
        'These are reconstructed predictions using revised data. WTI is the weekly average in USD per barrel two Fridays after the input week. Cushing stocks are in million barrels one Friday after the input week. The input week is assumed available by the following Thursday. Each refit only uses outcomes through the input week. Earlier 2025 outcomes can train later forecasts.','',
        '## Mean absolute error for 52 target weeks','',
        '| Target | Carry forward | Original | Extended | Selected window |',
        '|---|---:|---:|---:|---:|']
    tuning=['## Window selection','',
        'Original and extended use the existing 260-week cap. Select a separate cap for each extended model using only 2015–2024 mean absolute error. The expanding window uses all eligible history. Selection is for research only. The existing features have previously been studied on overlapping data, so 2025 is not a blind test.','',
        '| Target | 104 weeks | 260 weeks | 520 weeks | Expanding | Selected |',
        '|---|---:|---:|---:|---:|---|']
    tables=[]
    with (ROOT/'2025.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['series','input_week','target','actual','carry','original','extended','selected','original_abs_error','extended_abs_error','selected_abs_error'])
        for name,col,h in [('WTI',0,2),('Stocks',1,1)]:
            def run(panel,cap):
                return {r['target']:r for r in forecast(dates,y,col,h,panel,window=cap)['history']
                        if r['actual'] is not None and r['target'].year>=2015}
            original=run(None,260)
            candidates={k:run(x,k) for k in [104,260,520,len(rows)]}
            valid=[d for d in dates if 2015<=d.year<2025]
            def mae(model,ds,key='forecast'):
                return mean(abs(model[d][key]-model[d]['actual']) for d in ds)
            scores={k:mae(m,valid) for k,m in candidates.items()}
            best=min(scores,key=scores.get)
            tuning.append('| '+name+' | '+' | '.join(f'{v:.4f}' for v in scores.values())+' | '+('Expanding' if best==len(rows) else str(best))+' |')
            ds=[d for d in dates if d.year==2025]
            assert len(ds)==52
            models=[original,candidates[260],candidates[best]]
            errors=[mae(original,ds,'base')]+[mae(m,ds) for m in models]
            summary.append('| '+name+' | '+' | '.join(f'{e:.4f}' for e in errors)+' |')
            tables+=['## '+name,'','| Week ending | Actual | Carry forward | Original | Extended | Selected |','|---|---:|---:|---:|---:|---:|']
            for d in ds:
                r=original[d]
                pred=[m[d]['forecast'] for m in models]
                values=[r['actual'],r['base'],*pred]
                writer.writerow([name,r['origin'],d,*[round(v,6) for v in values+[abs(p-r['actual']) for p in pred]]])
                tables.append('| '+str(d)+' | '+' | '.join(f'{v:.3f}' for v in values)+' |')
            tables.append('')
    sources=['## Source workbooks','',
        'The input CSV retains EIA units. RWTC and RBRTE are dollars per barrel, both stock series are thousand barrels, utilization is percent and flows are thousand barrels per day. See the [driver definitions](../README.md#additional-inputs). Satellite data is excluded.','',
        *[f'- [{code}](https://www.eia.gov/dnav/pet/hist_xls/{code}w.xls)' for code in KEYS],
        '', 'Run python history.py to replay the archived snapshot. The optional --refresh replaces the input from current EIA workbooks, which can include revisions.']
    (ROOT/'README.md').write_text('\n'.join(summary+['']+tuning+['']+tables+sources)+'\n')


if __name__=='__main__':
    if '--refresh' in sys.argv:
        collect()
    replay()
