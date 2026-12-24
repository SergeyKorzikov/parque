# v0.2 city data

Moscow is the default global OSM view with five approximate destination shortcuts. No reuse-ready Moscow occupancy feed verified. Never color facilities from simulated or foreign data.

Singapore (#singapore) requests HDB counts from the browser every 60 seconds after completion while visible, with retry delays up to five minutes. No credentials. Use C lots only. Update time interpreted as UTC+8, not capture time. Age checked at fetch, provisional limit 10 minutes. Empty, invalid or failed feeds clear markers. API receives ordinary network requests. No position is sent to HDB.

Housing & Development Board via data.gov.sg, retrieved 2026-12-23 UTC, Singapore Open Data Licence https://data.gov.sg/open-data-licence
- https://data.gov.sg/datasets/d_23f946fa557947f93a8043bbef41dd09/view — download CSV and run python registry.py file.csv > public/hdb.json (pyproj, EPSG:3414 to 4326). 2276 unique IDs after geographic bounds check. Registry is static and requires refresh.
- https://data.gov.sg/datasets/d_ca933a644e55d34fe21f28b8052fac63/view — 1998 matches and 1691 recent against sample envelope time. Counts are facility totals only.
- The archived Vision view displayed rounded rectangles and historical Fusion results from PR 5. Run python export_vision.py annotations.json predictions.jsonl > ../../docs/archive/frames.json. Derived from https://huggingface.co/datasets/ajankelo/pklot_50 CC BY 4.0 by ajankelo, Almeida et al., PKLot – A robust dataset for parking lot classification, Expert Systems with Applications 42(11), 2015. No camera streams or photos.

Candidates only, no runtime integration or rights clearance yet:
- Hong Kong https://data.gov.hk/en-data/dataset/hk-dpo-datagovhk1-carpark-info-vacancy
- Lyon https://data.grandlyon.com/portail/fr/jeux-de-donnees/parkings-lyon-parc-auto-metropole-lyon-disponibilites-temps-reel/info
- Sydney https://opendata.transport.nsw.gov.au/dataset/car-park-api
- Moscow https://www.parking.mos.ru/faq/ public map only. Verify permission, timestamps and API before ingestion.

## v0.3.1
Production Pages shows parking information only. Research stays in repository documents. Camera and vision bookmarks open the Moscow map. The separate synthetic mode remains accessible via #demo, outside city navigation. No source or occupancy changes.
