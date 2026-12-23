# Full Frame Vision and online intake

## External test

[PKLot 50](https://huggingface.co/datasets/ajankelo/pklot_50) by ajankelo, CC BY 4.0 per dataset card, manually annotated derivative of Almeida, Oliveira, Silva Jr, Britto Jr and Koerich, PKLot – A robust dataset for parking lot classification, Expert Systems with Applications 42(11), 4937–4949 (2015). [License](https://creativecommons.org/licenses/by/4.0/). Changes locally: crop provided rectangles, grayscale and resize. No frames redistributed.

Use the environment and CNRPark archive from FUSION.md and the CNN checkpoint from README. The two torchvision checkpoints were regenerated using the same A-only recipe because experiment 04 did not persist them. ExtraTrees is refitted on A. Numerical identity across training runs is not guaranteed. No PKLot training, tuning or calibration.

```sh
base=https://huggingface.co/datasets/ajankelo/pklot_50/resolve/1fc8d17a6617ec0ea4d098ff55b497b6a40187ec
curl -fL "$base/images.zip" -o /tmp/pkimages.zip
curl -fL "$base/annotations.json" -o /tmp/pkannotations.json
python train_full.py /tmp/park.zip /tmp/full
python full_frame.py prepare /tmp/pkimages.zip /tmp/pkannotations.json /tmp/park.zip /tmp/full
python full_frame.py evaluate /tmp/full /tmp/model.pt
python -m unittest
```

Use a fresh local output directory. The evaluation writes historical per-region ensemble predictions there. The module also exposes infer_frame(PIL_image, regions, model) for a loaded CPU cnn.network and a mapping from camera-local IDs to pixel rectangles (left, top, width, height). Validate each camera layout before use. Camera movement requires re-registration. The external test uses original per-image boxes, not automatic localization. Labels only enter scoring. Region IDs do not establish physical identity across frames.

50 full frames, 7,250 annotations (4,745 free, 2,505 occupied). Counts pool regions, so dense views carry more weight. Repeated spaces are correlated. No site identifiers verified within the subset. Same matrix conventions as FUSION.md. Never infer live status from this test.

## SG-HDB — separate online facility source

[Carpark Availability, Housing & Development Board, data.gov.sg](https://data.gov.sg/datasets/d_ca933a644e55d34fe21f28b8052fac63/view), accessed 2026-12-23 UTC, [Singapore Open Data Licence](https://data.gov.sg/open-data-licence). One manual public GET per invocation, no key, payment or scheduled job.

```sh
python singapore.py > /tmp/sg.jsonl
```

A successful run at 20:34 UTC emitted 2,008 distinct facilities with car counts, including 1,688 with updates within a provisional ten-minute window. Treat zone-less update_datetime as Singapore local time. Source update time is distinct from receipt and may differ from sensing time. Invalid counts are skipped. Older and future rows carry recent=false. This feed provides counts for cars, not camera images or labels for individual spaces. Keep it out of space fusion. Before enabling polling verify quotas, update cadence, timeout/backoff and failure expiry. Join a reviewed facility coordinate registry and check representative IDs before any map publication.
