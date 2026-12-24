"""Registered, north-up crops of known external floating roofs only."""
import csv
from datetime import date
from pathlib import Path
import cv2
import numpy as np

cv2.setNumThreads(1)


def measure(gray, scale, elevation, azimuth, diameter, height):
    if not (0 < scale <= 1 and 5 < elevation < 85 and 0 <= azimuth <= 360
            and 5 <= diameter <= 160 and 1 <= height <= 50):
        raise ValueError("Check calibration, units and solar angles")
    radius = diameter / (2 * scale)
    if radius < 30 or 2*radius > min(gray.shape):
        raise ValueError("Require at least 60 pixels across a complete rim")
    rings = cv2.HoughCircles(cv2.GaussianBlur(gray,(5,5),1), cv2.HOUGH_GRADIENT,
                            1, radius, param1=80, param2=28,
                            minRadius=int(.94*radius), maxRadius=int(1.06*radius))
    if rings is None:
        raise ValueError("No matching circular rim")
    h,w = gray.shape
    center = np.array([w/2,h/2])
    x,y,r = min(rings[0].astype(float), key=lambda c: np.linalg.norm(c[:2]-center))
    if np.linalg.norm([x-w/2,y-h/2]) > radius*.3 or min(x,w-x,y,h-y)<r:
        raise ValueError("Recenter crop on one complete tank")
    # Parallel chords from the sunward rim toward the opposite rim.
    a = np.deg2rad(azimuth)
    light = np.array([np.sin(a),-np.cos(a)])
    widths = []
    for offset in np.linspace(-.35*r,.35*r,17):
        half = np.sqrt(r*r-offset*offset)
        t = np.arange(2,int(2*half)-2)
        xy = np.rint([x,y]+offset*light[::-1]*[1,-1]+(half-t[:,None])*light).astype(int)
        line = gray[xy[:,1],xy[:,0]].astype(float)
        split = np.argmax(line[3:]-line[:-3])
        edge = split+2
        if (edge>=3 and len(line)-edge>=6 and
            np.median(line[edge:])-np.median(line[:edge])>=30 and
            line[split+3]-line[split]>=25):
            widths.append(t[edge])
    if len(widths)<12:
        raise ValueError("Insufficient consistent dark-to-light edges")
    pixels = float(np.median(widths))
    scatter = float(np.percentile(np.abs(np.asarray(widths)-pixels),75))
    factor = scale*np.tan(np.deg2rad(elevation))/height
    fill = 1-pixels*factor
    if scatter>max(2,.15*pixels) or not 0<fill<1:
        raise ValueError("Shadow inconsistent with tank geometry")
    capacity = np.pi*(diameter/2)**2*height*6.28981
    return dict(fill=fill, barrels=capacity*fill, capacity=capacity, pixels=pixels,
                center=[x,y], radius=r, rays=len(widths), sensitivity_pp=100*factor)


def build(root=Path("imagery"), output=Path("panel.csv")):
    with (root/"manifest.csv").open() as f:
        rows = list(csv.DictReader(f))
    tanks, groups = {}, {}
    for row in rows:
        day = date.fromisoformat(row["available"])
        if date.fromisoformat(row["acquired"])>day:
            raise ValueError("Acquisition after availability")
        tank = row["tank"]
        dims = float(row["diameter"]),float(row["height"])
        if tanks.setdefault(tank,dims)!=dims or tank in groups.setdefault(day,{}):
            raise ValueError("Changed dimensions or duplicate tank")
        path = (root/row["file"]).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Image outside imagery folder")
        image = cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Unreadable crop {path.name}")
        groups[day][tank] = measure(image,float(row["scale"]),float(row["elevation"]),
                                    float(row["azimuth"]),*dims)
    if not groups or any(set(g)!=set(tanks) for g in groups.values()):
        raise ValueError("All dates must contain the same tanks")
    temp = output.with_suffix(".tmp")
    with temp.open("w") as f:
        f.write("available,fill\n")
        for day,g in sorted(groups.items()):
            fill = sum(m["barrels"] for m in g.values())/sum(m["capacity"] for m in g.values())
            f.write(f"{day},{fill:.8f}\n")
    temp.replace(output)
    print(len(groups),"dates,",len(tanks),"tanks per date")


if __name__ == "__main__":
    build()
