# Vision experiment 01 — single-space occupancy

Source CNRPark, Pisa, July 2015. G. Amato, F. Carrara, F. Falchi, C. Gennaro and C. Vairo, Car parking occupancy detection using smart camera networks and deep learning (2016). [Authors and archive documentation](https://cnrpark.it/). The project lists [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) for CNRPark-EXT. Scope here is local research on the authors' preliminary subset. Confirm separate image rights before reuse in public demonstrations or commercial distribution. No images, weights or per-record dataset are published.

Run from this directory with Python 3.12 in a clean virtual environment.

```sh
python -m pip install -r requirements.txt
curl -fL https://github.com/fabiocarrara/deep-parking/releases/download/archive/CNRPark-Patches-150x150.zip -o /tmp/park.zip
python -m unittest
python vision.py /tmp/park.zip /tmp/observations.jsonl
```

The script verifies the observed archive checksum, trains on A and evaluates B excluding exact byte duplicates across cameras. Only grayscale intensity and gradient statistics from pixels enter the classifier. No external weights or GPU required. CPU baseline selected because the authors supply individual crops. Full-frame detection and automatic slot discovery remain open.

See results.json. Rows are actual free, occupied. Columns are predicted free, occupied, then unknown for selective mode only. Binary threshold 0.5 gives 84.27% accuracy vs 74.55% always occupied. In selective mode scores between 0.25 and 0.75 abstain. These are exploratory thresholds without calibration. Of 1117 free predictions, 288 were occupied. 1737 of 6413 cases were unknown. Repeated frames from one lot are correlated. A held-out camera does not establish generalization to new sites.

JSONL is an intermediate historical record with camera-local slot ID and source-local capture time. Georeferencing and timezone verification are required before map schema conversion. Keep the map unchanged. Next test on an independent lot with a separate validation split for threshold selection.

## Experiment 02 — PyTorch CNN

Use the same Python environment and verified archive as above. Tested with Python 3.12 and PyTorch 2.8.0+cpu on Linux. Keep exports and checkpoints outside Git.

```sh
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m unittest
python vision.py /tmp/park.zip /tmp/b.jsonl
python cnn.py /tmp/park.zip /tmp/model.pt /tmp/cnn.jsonl
python compare.py /tmp/park.zip /tmp/b.jsonl /tmp/cnn.jsonl
```

Both scripts use the same verified ZIP and shared split loader. The comparison checks each export against camera B by capture time and slot in archive sort order, then independently counts the three outcomes. No training images or weights are committed. Load the local checkpoint into network() via load_state_dict(torch.load(path, weights_only=True)) and call eval() before inference.

Four convolution blocks operate on 40×40 grayscale crops normalized per example. Training from scratch uses seed 42, AdamW, ten fixed epochs on A, random horizontal flips and Gaussian noise. B was used for reporting only. No threshold search or checkpoint selection on B. CPU and library differences can affect numerical results.

See cnn-results.json and results.json with identical matrix conventions. Both use the same numerical thresholds. Scores are uncalibrated, so the share of answered cases varies. The same camera B benchmark has now been inspected for both experiments. Reserve a new lot for final evaluation. Neither model provides current occupancy or coordinates.
