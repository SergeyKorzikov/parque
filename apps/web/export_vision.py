"""Join local PKLot50 COCO labels and full_frame.py predictions, without photos."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
pred = {(r['frame'], r['region']): r['status']
        for r in map(json.loads, Path(sys.argv[2]).read_text().splitlines())}
frames = {im['id']: [] for im in data['images']}
for a in data['annotations']:
    i = a['image_id']
    frames[i].append([*map(round, a['bbox']), {'free':0,'occupied':1,'unknown':2}[pred[i, a['id']]], a['category_id']-1])
print(json.dumps(list(frames.values()), separators=(',', ':')))
