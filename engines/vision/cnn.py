"""Fixed protocol: train on A for 10 epochs, evaluate B once."""
import io
import json
import sys

import numpy as np
from PIL import Image
import torch
from torch import nn

from vision import classify, load


def pixels(data):
    with Image.open(io.BytesIO(data)) as im:
        return np.asarray(im.convert('L').resize((40, 40)))


def network():
    layers = []
    channels = 1
    for width in (12, 24, 48, 64):
        layers.extend([nn.Conv2d(channels, width, 3, padding=1, bias=False),
                       nn.BatchNorm2d(width), nn.ReLU(), nn.MaxPool2d(2)])
        channels = width
    return nn.Sequential(*layers, nn.AdaptiveAvgPool2d(1), nn.Flatten(),
                         nn.Dropout(.2), nn.Linear(64, 2))


def inputs(rows):
    x = torch.from_numpy(np.stack([r[1] for r in rows])).float()[:, None]
    return (x - x.mean((2, 3), keepdim=True)) / x.std((2, 3), keepdim=True).clamp_min(10)


def train(rows):
    model = network()
    x = inputs(rows)
    y = torch.tensor([r[2] for r in rows])
    optimizer = torch.optim.AdamW(model.parameters(), lr=.002)
    for epoch in range(10):
        for idx in torch.randperm(len(y)).split(128):
            batch = x[idx]
            flip = torch.rand(len(idx)) < .5
            batch[flip] = batch[flip].flip(3)
            batch += .08 * torch.randn_like(batch)
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(model(batch), y[idx])
            loss.backward()
            optimizer.step()
        print('epoch', epoch + 1, file=sys.stderr, flush=True)
    return model.eval()


def report(labels, scores):
    states = [classify(s) for s in scores]
    def counts(predictions, options):
        return [[sum(int(y == actual and p == option)
                     for y, p in zip(labels, predictions, strict=True))
                 for option in options] for actual in (0, 1)]
    binary = counts(scores >= .5, (False, True))
    return dict(binary=binary, accuracy=(binary[0][0]+binary[1][1])/len(labels),
                selective=counts(states, ('free', 'occupied', 'unknown')))


def run(path, checkpoint, output):
    torch.set_num_threads(4)
    torch.manual_seed(42)
    groups = load(path, pixels)
    model = train(groups['A'])
    torch.save(model.state_dict(), checkpoint)
    test = groups['B']
    with torch.inference_mode():
        scores = torch.cat([model(x).softmax(1)[:, 1] for x in inputs(test).split(128)]).numpy()
    with open(output, 'w', encoding='utf8') as stream:
        for (key, _, _, _), score in zip(test, scores, strict=True):
            day, clock, slot = key.split('_')
            print(json.dumps(dict(sourceId='CNRPark', parkingId='B:'+slot,
                                  status=classify(score), captureLocal=day+'_'+clock,
                                  modelVersion='cnn-v1', historical=True,
                                  coordinates=None)), file=stream)
    print(json.dumps(dict(train_A=len(groups['A']), test_B=len(test),
                          **report([r[2] for r in test], scores)), indent=2))


if __name__ == '__main__':
    run(*sys.argv[1:])
