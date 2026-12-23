"""CPU baseline on CNRPark single-space crops."""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix

SHA = '2dc9b13892595e599e1f5025ddcce08ef7287babbb978670580c60abd86c5fdb'


def features(data):
    with Image.open(io.BytesIO(data)) as image:
        gray = np.asarray(image.convert('L').resize((48, 48)), dtype=float)
    dy, dx = np.gradient(gray)
    channels = [gray, abs(dx), abs(dy), np.hypot(dx, dy)]
    blocks = np.stack(channels).reshape(4, 4, 12, 4, 12)
    return np.concatenate([op(blocks, axis=(2, 4)).ravel()
                           for op in (np.mean, np.std)])


def load(path, transform=features):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != SHA:
        raise ValueError('Unexpected archive checksum')
    groups = {'A': [], 'B': []}
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            match = re.fullmatch(r'([AB])/(busy|free)/(\d{8}_\d{4}_\d+)\.jpg', name)
            if match:
                camera, label, key = match.groups()
                data = archive.read(name)
                groups[camera].append((key, transform(data), int(label == 'busy'),
                                       hashlib.sha256(data).digest()))
    if sum(map(len, groups.values())) != 12584:
        raise ValueError({k: len(v) for k, v in groups.items()})
    train_hashes = {row[-1] for row in groups['A']}
    groups['B'] = [r for r in groups['B'] if r[-1] not in train_hashes]
    return groups


def classify(score):
    if score <= .25:
        return 'free'
    if score >= .75:
        return 'occupied'
    return 'unknown'


def run(path, output):
    groups = load(path)
    _, x, y, _ = zip(*groups['A'])
    keys, test, labels, _ = zip(*groups['B'])
    model = ExtraTreesClassifier(n_estimators=100, random_state=42, n_jobs=2)
    model.fit(x, y)
    scores = model.predict_proba(test)[:, 1]
    states = [classify(s) for s in scores]
    matrix = confusion_matrix(labels, scores >= .5, labels=[0, 1])
    selective = [[sum(a == label and b == state for a, b in zip(labels, states))
                  for state in ('free', 'occupied', 'unknown')] for label in (0, 1)]
    report = dict(train_A=len(y), test_B=len(labels), binary=matrix.tolist(),
                  accuracy=float(matrix.trace()/matrix.sum()),
                  majority_accuracy=max(np.bincount(labels)).item()/len(labels),
                  selective=selective)
    with open(output, 'w', encoding='utf8') as stream:
        for key, state in zip(keys, states):
            day, clock, slot = key.split('_')
            row = dict(sourceId='CNRPark', parkingId='B:'+slot, status=state,
                       captureLocal=day+'_'+clock, modelVersion='extra-trees-v1',
                       historical=True, coordinates=None)
            stream.write(json.dumps(row)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    run(*sys.argv[1:])
