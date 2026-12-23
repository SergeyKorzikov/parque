# Experiments 03–04 and observation fusion

Follow README experiments 01–02 first, retaining the original CNN checkpoint trained on A. Install matching CPU wheels on Linux, Python 3.12.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 torchvision==0.23.0
python -m unittest
python benchmark.py /tmp/park.zip /tmp/model.pt
```

The reference checkpoint is produced by cnn.py with seed 42. Numerical results may vary across CPUs. No external pretrained weights are loaded. [TorchVision](https://github.com/pytorch/vision#models) cautions that weights may have separate terms. Clearance for downstream use remains unresolved. No additional image source is authorized by this experiment.

## Protocol

The same CNRPark split (6,171 camera A crops, 6,413 camera B crops) feeds all four classifiers. The script checks crop hashes in order. ExtraTrees uses the original handcrafted features. CNN uses the original checkpoint. MobileNetV3-Small and ResNet18 use stock architectures with two outputs, random initialization, repeated grayscale channels at 40×40, the CNN normalization and augmentation, AdamW at 0.001 and ten epochs each. This is a small-input baseline. Standard downsampling may lose spatial information. No ImageNet transfer learning or hyperparameter search was performed.

benchmark.json reports rows actual free/occupied and columns predicted free/occupied (binary threshold 0.5) or free/occupied/unknown (abstain inside 0.25–0.75). mean_four averages four uncalibrated occupied scores on the **same crop** with equal weights. Those scores share training data and errors. Compare false-free counts together with coverage and precision of free calls. B is a repeatedly inspected benchmark from one lot, so reserve a new lot for independent evaluation.

## Separate observations of one space

fusion.py consumes registered observations with explicit provenance. An adapter must validate visibility, source eligibility, timestamps and global space mapping before calling fuse. Route similar cameras through a shared classifier first. Assess aerial views separately. A sensor can provide a state directly. Never vote multiple models on one frame as independent cameras.

Pass an aware evaluation time, an explicit freshness limit, registered space and allowlist. Only the latest eligible timestamp per source participates. Replays are deduplicated. A single eligible known state is allowed. Conflicts, any participating unknown or no evidence produce unknown. Evidence retains timestamps and source names. Output describes recent evidence only. The caller must preserve capture times and must never treat evaluation time as capture time.

Tests use artificial events. The two CNRPark camera-local slot identifiers do not establish a common physical location. No paired real observations were fused. No live map output or fixed production freshness threshold. Next collect synchronized, authorized, co-registered observations and compare single-source versus fused false-free rate and coverage on separate sites.
