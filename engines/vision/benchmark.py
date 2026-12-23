"""Single-crop model comparison. B never participates in training."""
import sys
import json
import torch
import numpy as np
from torch import nn
from torchvision import models
from sklearn.ensemble import ExtraTreesClassifier
import cnn
import vision


def fit(factory, train, test, labels, save=None):
    torch.manual_seed(42)
    model = factory(weights=None, num_classes=2).to(memory_format=torch.channels_last)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001)
    for epoch in range(10):
        for idx in torch.randperm(len(train)).split(128):
            batch = train[idx]
            flip = torch.rand(len(idx)) < .5
            batch[flip] = batch[flip].flip(3)
            batch += .08 * torch.randn_like(batch)
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(model(batch.expand(-1, 3, -1, -1)), labels[idx])
            loss.backward()
            optimizer.step()
        print(factory.__name__, epoch+1, file=sys.stderr, flush=True)
    if save:
        torch.save(model.state_dict(), save)
    model.eval()
    with torch.inference_mode():
        return torch.cat([model(x.expand(-1, 3, -1, -1)).softmax(1)[:, 1]
                          for x in test.split(128)]).numpy()


def run(path, checkpoint):
    torch.set_num_threads(4)
    groups = vision.load(path, cnn.pixels)
    a, b = groups['A'], groups['B']
    x, test = cnn.inputs(a), cnn.inputs(b)
    y = torch.tensor([r[2] for r in a])
    labels = [r[2] for r in b]
    scores = {}
    for factory in (models.mobilenet_v3_small, models.resnet18):
        scores[factory.__name__] = fit(factory, x, test, y)
    model = cnn.network()
    model.load_state_dict(torch.load(checkpoint, map_location='cpu', weights_only=True))
    model.eval()
    with torch.inference_mode():
        scores['cnn'] = torch.cat([model(t).softmax(1)[:, 1] for t in test.split(128)]).numpy()
    trees = vision.load(path)
    for camera in groups:
        if [r[-1] for r in groups[camera]] != [r[-1] for r in trees[camera]]:
            raise ValueError('Crop order mismatch')
    forest = ExtraTreesClassifier(n_estimators=100, random_state=42, n_jobs=2)
    forest.fit([r[1] for r in trees['A']], y.numpy())
    scores['trees'] = forest.predict_proba([r[1] for r in trees['B']])[:, 1]
    scores['mean_four'] = np.mean(list(scores.values()), axis=0)
    print(json.dumps({k: cnn.report(labels, v) for k, v in scores.items()}, indent=2))


if __name__ == '__main__':
    run(*sys.argv[1:])
