"""Full-frame occupancy using supplied pixel rectangles."""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.ensemble import ExtraTreesClassifier
from torchvision import models
import cnn
import vision


def crop(image, box):
    x, y, w, h = box
    if not (0 <= x < x+w <= image.width and 0 <= y < y+h <= image.height):
        raise ValueError(box)
    buf = io.BytesIO()
    image.crop((x, y, x+w, y+h)).save(buf, 'PNG')
    return buf.getvalue()


@torch.inference_mode()
def infer_frame(image, regions, model):
    """Map a fixed camera layout to crop predictions without any labels."""
    if not regions:
        return {}
    x = cnn.inputs([(None, cnn.pixels(crop(image, box))) for box in regions.values()])
    model.eval()
    scores = torch.cat([model(t).softmax(1)[:, 1] for t in x.split(128)])
    return {key: vision.classify(score) for key, score in zip(regions, scores.tolist(), strict=True)}


def prepare(archive, annotations, cnr, root):
    rows, ids, labels = [], [], []
    for path, sha in [(archive, '5f7297def0f1d621dd05bee8acedeb3619b4eed2076f2f5fe977a66e6fa848c2'),
                      (annotations, '32904b9d9edc9c40dba17641f8bd1b07a7a94d5af5d415007e4b57282550799e')]:
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha:
            raise ValueError(path)
    data = json.loads(Path(annotations).read_text())
    with zipfile.ZipFile(archive) as z:
        for meta in data['images']:
            with Image.open(io.BytesIO(z.read('images/'+meta['file_name']))) as im:
                assert im.size == (meta['width'], meta['height'])
                for a in data['annotations']:
                    if a['image_id'] == meta['id']:
                        rows.append(crop(im, a['bbox']))
                        ids.append([meta['id'], a['id']])
                        labels.append({1: 0, 2: 1}[a['category_id']])
    train = vision.load(cnr)['A']
    forest = ExtraTreesClassifier(n_estimators=100, random_state=42, n_jobs=2)
    forest.fit([r[1] for r in train], [r[2] for r in train])
    trees = forest.predict_proba([vision.features(r) for r in rows])[:, 1]
    np.savez(Path(root)/'inputs.npz', ids=ids, labels=labels, trees=trees,
             pixels=np.stack([cnn.pixels(r) for r in rows]))


@torch.inference_mode()
def evaluate(root, checkpoint):
    torch.set_num_threads(4)
    root = Path(root)
    data = np.load(root/'inputs.npz')
    x = cnn.inputs([(None, p) for p in data['pixels']])
    scores = {'trees': data['trees']}
    for factory in (cnn.network, models.mobilenet_v3_small, models.resnet18):
        small = factory == cnn.network
        model = factory() if small else factory(weights=None, num_classes=2)
        file = checkpoint if small else root/(factory.__name__+'.pt')
        model.load_state_dict(torch.load(file, weights_only=True, map_location='cpu'))
        model.eval()
        batch = x if small else x.expand(-1, 3, -1, -1)
        scores['cnn' if small else factory.__name__] = torch.cat(
            [model(t).softmax(1)[:, 1] for t in batch.split(128)]).numpy()
    scores['mean_four'] = np.mean(list(scores.values()), axis=0)
    with (root/'predictions.jsonl').open('w') as stream:
        for (frame, region), score in zip(data['ids'].tolist(), scores['mean_four'], strict=True):
            print(json.dumps(dict(frame=frame, region=region, status=vision.classify(score),
                                  historical=True, source='PKLot50')), file=stream)
    print(json.dumps({k: cnn.report(data['labels'], v) for k, v in scores.items()}, indent=2))


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare(*sys.argv[2:])
    else:
        evaluate(*sys.argv[2:])
