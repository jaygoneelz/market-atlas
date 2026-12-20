"""Turn the ONS ITL1 boundary file into small SVG paths for the web app's region map."""
import argparse
import json
import math
from pathlib import Path

from shapely.geometry import shape

WIDTH = 360
LAT0 = 54.5


def project(lon: float, lat: float) -> tuple[float, float]:
    return lon * math.cos(math.radians(LAT0)), -lat


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--geojson", default="data/raw/geo/itl1.geojson")
    p.add_argument("--out", default="app/src/data/regions.json")
    p.add_argument("--tolerance", type=float, default=0.012)
    args = p.parse_args(argv)
    features = json.loads(Path(args.geojson).read_text())["features"]
    shapes = {}
    for f in features:
        code = f["properties"]["ITL121CD"]
        geom = shape(f["geometry"]).simplify(args.tolerance, preserve_topology=True)
        polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        # drop specks (tiny islands) that add bytes but can't be seen at this size
        polys = [g for g in polys if g.area > 0.0015]
        shapes[code] = (polys, f["properties"]["ITL121NM"], geom.representative_point())
    pts = [project(x, y) for polys, _, _ in shapes.values() for g in polys for x, y in g.exterior.coords]
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    scale = WIDTH / (maxx - minx)
    height = round((maxy - miny) * scale)

    def xy(lon, lat):
        x, y = project(lon, lat)
        return f"{(x - minx) * scale:.1f},{(y - miny) * scale:.1f}"

    regions = []
    for code, (polys, name, centre) in sorted(shapes.items()):
        d = " ".join("M" + " L".join(xy(x, y) for x, y in g.exterior.coords[:-1]) + "Z" for g in polys)
        cx, cy = (float(v) for v in xy(centre.x, centre.y).split(","))
        regions.append({"code": code, "name": name, "d": d, "cx": round(cx, 1), "cy": round(cy, 1)})
    out = {"width": WIDTH, "height": height,
           "source": "ONS International Territorial Level 1 (January 2021) Boundaries UK BUC, OGL v3", "regions": regions}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, separators=(",", ":")))
    print(f"{len(regions)} regions, {Path(args.out).stat().st_size / 1024:.0f} KB, {WIDTH}x{height}")


if __name__ == "__main__":
    main()
