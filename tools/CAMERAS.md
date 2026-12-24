# Moscow camera pipeline · 0.6.0

## Audit on 24 Dec 2026 UTC

[OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, via [Geofabrik Central Federal District](https://download.geofabrik.de/russia/central-fed-district.html), 23 Dec extract. Unique nodes tagged man_made=surveillance or amenity=webcam inside 12 administrative polygons, excluding non-camera types from the camera column. Counts describe the extract only. An empty district does not imply it lacks cameras.

|District|Records|Explicit camera tags|Records with URL fields after type filter|
|---|---:|---:|---:|
|ВАО|686|625|0|
|ЗАО|12|11|0|
|ЗелАО|0|0|0|
|НАО|66|64|1|
|САО|53|40|0|
|СВАО|153|61|0|
|СЗАО|46|43|0|
|ТАО|43|43|4|
|ЦАО|213|184|2|
|ЮВАО|52|50|0|
|ЮЗАО|176|7|0|
|ЮАО|126|92|0|
|Total|1626|1220|7|

No direct HLS links in those fields. No devices contacted. The 1,000 playable-source goal remains open.

Independently sampled four [CamRealtime](https://camrealtime.ru/moskva/) pages and 66 [YouWebcams](https://youwebcams.org/location/moskva/) entries. 53 unique exact HLS URLs across both catalogs. First pass after provider review yielded 36 decoded frames, eight 404s, five 503s, three 403s and one timeout. Retried the successes and timeout twice. 33 URLs returned three distinct JPEGs, four returned two. Six supplied HLS program time. Different URLs may relay the same view. Timestamps and image changes alone cannot establish freshness or valid stall geometry.

The three existing layouts passed a local collector run. A single sample returned 16 likely vehicles and one unknown over 17 image positions. No ground truth, new validated layout or new permission for redistribution established. Only local personal processing of user-selected authorized sources. No hosting of imagery, streams, camera locations from OSM, or observational histories. No new paid services. Keep catalog snapshots private and delete them after review.

## Reproduce locally

Python packages for the respective steps include osmium and shapely for district counts, requests, beautifulsoup4, numpy and opencv-python-headless plus system ffmpeg for video, and playwright with a Chromium build supporting H.264 for the local collector. Use the verified YOLOX-S model described in discover.py. Run from repository root with scratch paths outside the checkout. Check provider permissions before processing. Each catalog invocation samples once. Run three times at least a minute apart with separate output directories.

```sh
python tools/districts.py /private/central-fed-district.osm.pbf
python tools/catalog.py /private/first --save-urls
python tools/catalog.py /private/second
python tools/catalog.py /private/third
python tools/screen.py /private/yolox_s.onnx /private/first /private/second /private/third
python -m unittest discover -s tools
(cd apps/web && npm ci && npm test && npm run build)
python -m playwright install chromium
python tools/collector.py /private/approved.json
```

Copy only authorized URLs from feeds.json into approved.json as a JSON string array. Each URL must match a reviewed SHA-256 fingerprint in apps/web/src/views.ts. Screen output is a review queue. Validate frame alignment, time, location and permissions before registering a view. Free status requires designated slot geometry and empty references. Never infer legal parking from vehicle rows.

Collector runs a separate Chromium processor without rendering the map. It shares the browser worker and model, keeps results in memory and serves the local build at http://127.0.0.1:8791/#local. This mode polls same-origin observations every five seconds. Data expire after 90 seconds. Stop with Ctrl+C. No always-on server is provisioned. GitHub Pages retains direct opt-in camera links with viewport-based processing while the page is visible. Only the local mode separates video processing from the map browser completely.
