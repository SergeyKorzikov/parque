"""Convert the official HDB Carpark Information CSV to WGS84."""
import csv
import json
import sys
from pyproj import Transformer

project = Transformer.from_crs(3414, 4326, always_xy=True)
registry = {}
with open(sys.argv[1], encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        key = row['car_park_no'].strip()
        lon, lat = project.transform(float(row['x_coord']), float(row['y_coord']))
        if key and 103.55 < lon < 104.1 and 1.1 < lat < 1.5:
            registry[key] = [round(lon, 6), round(lat, 6), row['address']]
print(json.dumps(registry, separators=(',', ':')))
