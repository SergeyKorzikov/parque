# Architecture — v0.1 foundation

```text
OpenFreeMap style / OpenMapTiles vector POIs
                  │
        real discovery adapter
                  │
        client-side domain types ───── separately scoped demo fixture
                  │                               │
               MapLibre GL JS + React map / details / layer controls
                  │
                Vite dist
                  │
               GitHub Pages
```

The browser renders geographic data directly; there is no backend. Map POI data is processed only for viewing the visible map, not collected into a derivative database. Tile coordinate IDs are ephemeral; they must not be reused as persistent space identifiers. The feature adapter accepts only `poi.subclass=parking` point features and never turns other POIs or source attributes into availability status.

The parking view uses three independent switches: discovery, last-known availability, coverage. Real availability is unknown for all facilities. No monitored coverage is claimed. Real mode never displays synthetic features. Demo mode shows fabricated individual spots and a fictional footprint while geography remains a normal basemap.

The schema in `schemas/parking-observation.schema.json` is a proposed interoperability contract for future data/vision/geo engines, not a persistence service or live source. It includes observation, acquisition and processing time separately, mode, confidence and provenance. Real coverage must come from verified visible footprint of an actual data source.

## Next iteration

1. Research and register one genuinely usable observation source.
2. Verify license, retrieval, visibility/georeferencing, timestamps and repeatability.
3. Add a source adapter that emits the contracted discovery features, observations and coverage footprints with IDs, source links and time.
4. Validate source against manually labelled images and report limits, including unknowns.

No fees, prediction, server or ML training are introduced at this stage.

## Limitations

- Parking POI tiles are generalized and incomplete. Counts are visible map features, not authoritative facilities/capacity or total coverage. Feature coordinates may be approximate, names may use local language, and parking legality/access/current existence may differ.
- Mapping data is neither a vehicle observation nor a live feed. Map style updates are independent of real occupancy.
- Public map hosting has no availability guarantee; a network or WebGL error can block or degrade the map. No tiles are cached for offline use.
- No location telemetry is collected by parque. The provider receives the ordinary tile requests for the viewed geography, including location-based views when requested. Do not use while driving.

### Public parking viewing pages (0.6.2)

The Moscow map's public viewing layer contains approximate landmark/complex centers and links to publicly advertised viewing pages, with a historical preview check date. It is independent from parking status and from opt-in camera profiles; links are opened only by the user and never initiate automated video requests or count as occupancy observations. Hide the redundant public area marker when its related opt-in profile is connected. The layer is not available in another city or synthetic demo.

### Multi-root discovery and daylight layout calibration (0.6.3)

The scheduled catalog discovery rotates five roots per hour, with 34 independently sourced public roots including twelve district search scopes. Each root has a bounded page count and shared robots cache; fingerprints deduplicate across roots in the same run. The durable verified ledger is independent of all candidate reports. Search scope is not proof of a camera's coordinates. The same reviewed opt-in camera profiles now use separate day and night scene signatures, and the browser resamples transiently unreadable frames in a bounded window rather than replacing capture times. The row model still requires classifier agreement and freshness. A larger verified row layout is displayed compactly at city zoom. No automatic free-bay, camera or legal-space claim is inferred from a detected vehicle row.

### Multi-protocol camera intake and image-layout review
Public discovery now records typed media declarations separately from player references. Static parsing is supplemented by a bounded rendered-public-DOM adapter. Only independently approved source media can reach the frame sampler. HLS/DASH transport advancement is not occupancy evidence. MJPEG/snapshot decoding is available for reviewed sources, but a changed image is not a validated source clock. The local row proposal pipeline uses the existing YOLOX-S and exported CNN, fixed-view checks and independently verified capture times; it outputs unregistered image-space review candidates, never inferred geographic bays. Map release requires separate source rights, location, time, stable view and geometry validation. Operator booking inventory and public operator viewing links remain independent from sensor observations.

### Moscow default camera-area map (0.6.6)
Registry geometry is independent of per-browser stream connection. The bare root fits all reviewed area markers; no feed permission or URL is implied by a grey marker. The sidebar distinguishes connected sessions from reviewed areas and links to public source pages. Session storage remembers only fingerprint-matched user-provided public feed links within the tab; Disconnect clears them. No shared/public stream, credentials, or observation storage. The browser regression exercises the actual built page at bare root, desktop and mobile, with a deterministic neutral map style.

0.6.7: a direct live-browser check of 0.6.6 confirmed the camera list but WebGL map was unavailable in that browser. A zero-network, coordinate-based schematic camera overview now appears immediately while loading and remains on map failure. It contains the same eleven area locations, linked to public source pages, and explicitly does not depict streets or individual spaces. A separate disabled-WebGL browser regression ensures the state is not blank.

0.6.8: public catalogue audits store page-level sanitized fingerprints and transport outcomes separately from the verified physical-view ledger. The hourly manifest budget is now 48; Carsapa traffic pages and the Russian Webcamera24 district navigation are included in the rotating bounded crawl. Multiple independently confirmed viewpoints of one project share a geographic area, with separate public source links instead of fabricated camera coordinates or overlapping duplicate pins. CityZEN is added at its published approximate project center. Clean-root and no-WebGL views now contain 12 areas; 4 parking-profile areas and 8 public viewing markers. The additional Metropolia view is a row candidate only, not a calibrated occupancy source.

### Parking-first product view (0.6.9, supersedes the camera-area homepage)

The public camera viewing catalogue is a technical discovery asset only. Moscow defaults to the central street-level parking map. The map displays only mapped parking POIs and fresh, valid observation aggregates, not locations of cameras or candidate streams. Approximate monitored areas with at least one verified occupied position are shown as observations, not as individual legally designated bays; markers with missing/all-unknown/stale readings are omitted. No artificial green vacancies.

When WebGL fails, the same parking vector POI layer is decoded in a Leaflet raster street map. Only viewport-intersecting z14 tiles (up to 16 per refresh) are requested, no offline prefetch or bulk download. Attribution remains visible. Raster basemap: OpenStreetMap standard interactive tiles; policy https://operations.osmfoundation.org/policies/tiles/ (no offline/bulk; best effort). OpenFreeMap provides the parking POI data for both engines. Practical central Moscow z14 tile check, 29 Dec: 120 mapped parking POIs, not spaces or availability. This is a sampled tile, not a Moscow-wide count.

The frontend polls sanitized aggregate JSON every 15 seconds, accepts only known calibrated profiles, exact per-profile state counts and fresh source times, and rejects unverified free bays. The persistent collector can atomically export aggregate snapshots (`tools/collector.py --snapshot-file /path/observations.json`) for a separately authorized host. No raw camera URLs or frames are in the endpoint. Pages build variable `PARQUE_MOSCOW_OBSERVATIONS_URL` selects that endpoint; default file is empty. Hosting and usage permission for continuous shared Moscow observations remain prerequisites. No paid service introduced.
