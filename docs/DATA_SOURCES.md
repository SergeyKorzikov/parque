# Global Parking Data Registry — initial map source

## MAP-01 — OpenFreeMap public instance

- State: **verified for base map and mapped parking POI discovery**, not an observation source.
- Provider: OpenFreeMap, global vector tiles; underlying OpenStreetMap / OpenMapTiles.
- Official documentation: https://openfreemap.org/ and https://openfreemap.org/quick_start/
- Style (dark): https://tiles.openfreemap.org/styles/dark
- TileJSON: https://tiles.openfreemap.org/planet
- Schema: https://openmaptiles.org/docs/schema/
- Rights: https://www.openstreetmap.org/copyright and https://openmaptiles.org/docs/. OSM data is provided under ODbL; attribution must be visible. No local derivative database or redistributed tile collection in this release. Any future extraction, redistribution, training or combined database needs its own rights assessment.
- Cost: Provider states its public instance is free without registration, API key or request quota. No billing or paid tier connected. Public availability is not guaranteed; monitor use and policy changes. No automated bulk tile download, prefetch or offline tile cache.
- Practical audit (2026-12-23):
  - Successfully fetched Dark style JSON. It contains vector source `openmaptiles` using the above planet TileJSON.
  - Successfully retrieved TileJSON. It exposes the `poi` layer, including `subclass`, `name`, and localized label fields, with attribution to OpenFreeMap, OpenMapTiles and OpenStreetMap.
  - Retrieved and decoded one Moscow z14 tile at x=9904, y=5121. Snapshot URL: https://tiles.openfreemap.org/planet/20261220_080001_pt/14/9904/5121.pbf
  - Found 4,516 POI features overall, 120 with `subclass=parking`. These are mapped parking POIs, **not 120 individual parking spaces** and not observations of cars. No independent field validation was performed.
- Geographical precision: source tile points / generalized features, not individual spot geometry. Initial display at zoom >=14. Actual completeness and coverage not measured.
- Observation timestamp: unknown. Tile generation date is not a parking observation timestamp.
- Availability suitability: **No**. Cannot infer occupancy, capacity, legal access, price or current conditions. All real-mode features remain availability unknown, with no verified coverage polygon.
- Data provenance: provider links and visible attribution. No secret or API key.
- Pending: global sampling, access/fee fields (only if reliable), verified occupancy observations, suitable imagery/rights, CV, real coverage.

## DEMO-01 — synthetic UI fixture

- State: synthetic, not a data source or model experiment.
- Eight illustrative points and a rectangular fictitious footprint. The reference scenario time is 2026-01-01 12:00 UTC for known simulated states; unknowns have no timestamp.
- Real mode never uses this fixture. All demo screens identify data as simulated; no evidence of technology performance is claimed.

## Availability registry

No source for real availability is connected. Research of actual and legally usable observations is next. Do not substitute inferred OSM data or a candidate camera for verified observations.

## RU-OPERATOR-01 — direct parking operator review

Official [Sheremetyevo Parking](https://parking.svo.su/) describes real-time free-space data from its own CV-based system; see [operator announcement](https://parking.svo.su/news/detail/novye-tarify-parkovok-s-23-dekabrya-2026-goda) and [official availability diagram](https://parking.svo.su/en/occupiedplaces). The checked public pages returned HTTP 200, but the raw HTML did not establish a machine-readable, current count with independent capture time. Sheremetyevo is in Moscow Oblast, not Moscow city. No camera feed, count redistribution license or source observation timestamp was confirmed. Link out to the official site; do not count airport facilities or cameras toward Moscow-city camera coverage.

[A1 PARK](https://a1park.com/) publishes booking inventory on its public property pages. A follow-up audit of 19 distinct public property pages found 16 booking-inventory responses, two invalid counts (available exceeded total), and one request error; none included an independently verified observation timestamp. This is operator booking inventory with unverified physical occupancy semantics and no capture timestamp, not measurements of free road spaces. Implemented a strict intake parser with mismatch/invalid-count rejection; no inventory count feeds map availability. In 0.6.5 the Moscow dialog provides links to the official operator pages for direct user consultation, separately from camera data. No paid API, registration, booking or automated republication.

### 0.6.9 parking map correction (29 Dec 2026)
The parking discovery layer reads OpenFreeMap's actual OSM parking POIs at street zoom; a central Moscow z14 tile decoded 120 facilities (not parking spaces). On WebGL failure, raster OSM tiles are used for normal interactive viewing, with the same vector POI data and a bounded viewport request budget. See https://operations.osmfoundation.org/policies/tiles/ for usage requirements. The camera discovery catalogue is not a public parking data layer. Only current validated parking observations enter the availability layer; no catalogue links or unobserved camera markers. No shared continuous source is configured by default.
