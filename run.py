"""Run once, or repeat every 24 hours with --daily."""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import time
from fastapi.encoders import jsonable_encoder
from app import report, scenes
from vision import build


def cycle():
    subprocess.run([sys.executable,"refresh.py"],check=True,timeout=150)
    if Path("imagery/manifest.csv").exists():
        build()
    result = jsonable_encoder(report())
    folder = Path("runs")/result["week"]
    folder.mkdir(exist_ok=True,parents=True)
    issued = datetime.now(timezone.utc).isoformat()
    rows = []
    for name,model in result["models"].items():
        if model["history"] and model["history"][-1]["origin"]==result["week"]:
            rows.append(dict(series=name,issued=issued,**model["history"][-1]))
    if not (folder/"issued.json").exists():
        (folder/"input.csv").write_bytes(Path("weekly.csv").read_bytes())
        if Path("panel.csv").exists():
            (folder/"panel.csv").write_bytes(Path("panel.csv").read_bytes())
        with (folder/"issued.json").open("x") as f:
            json.dump(rows,f,indent=2)
    print("Forecast archive",folder,flush=True)
    try:
        (folder/"scenes.json").write_text(json.dumps(scenes(),indent=2))
    except Exception:
        logging.exception("Scene metadata unavailable, retained forecasts")


if __name__=="__main__":
    if "--daily" not in sys.argv:
        cycle()
    else:
        while True:
            try:
                cycle()
            except Exception:
                logging.exception("Cycle failed, inspect sources and manifest")
            time.sleep(86400)
