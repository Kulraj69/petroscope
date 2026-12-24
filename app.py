"""Local Cushing research service. Run from the project directory."""
import csv
from datetime import date, timedelta
from pathlib import Path
import numpy as np
from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import FileResponse
import httpx

app = FastAPI()


def load(path="weekly.csv"):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    dates = [date.fromisoformat(r["week"]) for r in rows]
    values = np.array([[float(r["wti"]), float(r["stocks_kb"])/1000] for r in rows])
    if len(rows) < 110 or not np.isfinite(values).all() or (values[:, 1] < 0).any():
        raise ValueError("Need 110+ valid weekly records")
    if dates[0].weekday() != 4 or any((b-a).days != 7 for a,b in zip(dates, dates[1:])):
        raise ValueError("Expected consecutive Fridays")
    return dates, values


def satellite(dates, path="panel.csv"):
    # One fixed-panel aggregate per publication date, available by Thursday.
    with open(path) as f:
        panel = sorted((date.fromisoformat(r["available"]), float(r["fill"])) for r in csv.DictReader(f))
    if any(not 0 <= v <= 1 for _,v in panel):
        raise ValueError("Invalid fill fraction")
    result = []
    for d in dates:
        valid = [v for t,v in panel if 0 <= (d-t).days+6 <= 6]
        result.append(valid[-1] if valid else np.nan)
    return np.array(result)


def forecast(dates, y, col, horizon, panel=None, *, window=260):
    # Index i is the most recently published joint week.
    x = np.column_stack([y - np.roll(y, k, axis=0) for k in (1,4)])
    if panel is not None:
        x = np.column_stack([x, panel])
    history = []
    for i in range(4, len(y)):
        idx = np.arange(max(4,i-horizon-window+1), i-horizon+1)
        idx = idx[np.isfinite(x[idx]).all(axis=1) & np.isfinite(y[idx+horizon,col])]
        if len(idx) < 104 or not np.isfinite(x[i]).all():
            continue
        mu, scale = x[idx].mean(0), x[idx].std(0).clip(1e-8)
        z = (x[idx]-mu)/scale
        change = y[idx+horizon,col]-y[idx,col]
        beta = np.linalg.solve(z.T@z + 25*np.eye(z.shape[1]), z.T@(change-change.mean()))
        base = y[i,col]
        pred = base + change.mean() + (x[i]-mu)/scale @ beta
        history.append(dict(origin=dates[i], target=dates[i]+timedelta(weeks=horizon),
                            base=base, forecast=pred,
                            actual=y[i+horizon,col] if i+horizon<len(y) else None))
    scored = [r for r in history if r["actual"] is not None]
    metrics = {k:float(np.mean([abs(r[k]-r["actual"]) for r in scored]))
               for k in ("forecast","base")} if scored else {}
    return dict(n=len(scored), mae=metrics, history=history)


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/report")
def report():
    dates, y = load()
    models = {}
    panel = satellite(dates) if Path("panel.csv").exists() else None
    for name,col,h in [("WTI",0,2),("Stocks",1,1)]:
        models[name] = forecast(dates,y,col,h)
        if panel is not None:
            enhanced = forecast(dates,y,col,h,panel)
            base = {r["origin"]:r for r in models[name]["history"]}
            paired = [base[r["origin"]] for r in enhanced["history"] if r["actual"] is not None]
            enhanced["matched_mae"] = float(np.mean([abs(r["forecast"]-r["actual"]) for r in paired])) if paired else None
            models[name+" + panel"] = enhanced
    return dict(week=dates[-1], latest=y[-1].tolist(), models=models,
                panel_weeks=int(np.isfinite(panel).sum()) if panel is not None else 0,
                ledger=ledger(dates,y))


@app.get("/scenes")
def scenes():
    try:
        r = httpx.get("https://earth-search.aws.element84.com/v1/search",
                      params=dict(collections="sentinel-2-l2a", bbox="-96.84,35.88,-96.69,35.99", limit=12),
                      timeout=12)
        r.raise_for_status()
        return [dict(id=f["id"], time=f["properties"]["datetime"],
                     clouds=f["properties"].get("eo:cloud_cover"),
                     preview=f["assets"].get("thumbnail",{}).get("href"))
                for f in r.json()["features"]]
    except (httpx.HTTPError, ValueError, KeyError, ImportError) as exc:
        raise HTTPException(502,"Earth Search unavailable") from exc


@app.post("/measure")
def analyze(scale: float, elevation: float, azimuth: float, diameter: float, height: float,
            size: int, data: bytes = Body(media_type="application/octet-stream")):
    from vision import measure
    if not 60 <= size <= 2048 or len(data)!=size*size:
        raise HTTPException(422,"Expected a square grayscale crop up to 2048 pixels")
    try:
        return measure(np.frombuffer(data,np.uint8).reshape(size,size),scale,elevation,azimuth,diameter,height)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


def ledger(dates, values):
    import json
    observed = dict(zip(map(str,dates),values))
    rows = []
    for path in sorted(Path("runs").glob("*/issued.json"), reverse=True):
        for r in json.loads(path.read_text()):
            if r["target"] in observed:
                r["actual"] = observed[r["target"]][int(r["series"].startswith("Stocks"))]
                r["error"] = abs(r["actual"]-r["forecast"])
            rows.append(r)
    return rows
