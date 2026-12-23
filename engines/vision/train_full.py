from benchmark import fit, models, vision, torch, cnn

torch.set_num_threads(4)
import sys
from pathlib import Path
root = Path(sys.argv[2])
root.mkdir(exist_ok=True)
a = vision.load(sys.argv[1], cnn.pixels)['A']
x = cnn.inputs(a)
for factory in (models.mobilenet_v3_small, models.resnet18):
    fit(factory, x, x[:1], torch.tensor([r[2] for r in a]), root / (factory.__name__+'.pt'))
