# Product and architecture decisions

Confirmed by the founder, 2026-12-23:

| Decision | Selection |
| --- | --- |
| Stack | React + TypeScript + Vite + MapLibre GL JS; CV/Python later |
| Target | Responsive PWA on GitHub Pages first; native apps later |
| Language | English |
| Theme | Dark, neutral greys; red/green status accents on the map |
| Data | Real data and an independent, visibly labelled synthetic demo |
| Sequence | Map and data schema first, research and CV integration later |
| Git | Feature branches and Pull Requests; no app commits to main |
| Budget | $0 additional expense before MVP AND investment |
| Geography | Global; initial viewport Moscow only |

Implementation decisions for 0.1:
- Use OpenFreeMap public Dark style as the initial default, and its OpenMapTiles POI layer for OSM parking facility discovery. This is a replaceable adapter, not a verified occupancy source. See the audit in DATA_SOURCES.md.
- At zoom >= 14, show mapped facilities from the visible tile view; no expensive third-party search calls, no geocoder or automatic requests to municipal APIs.
- No verified monitoring coverage yet: dark grey baseline, clear no-data message; a fictional coverage footprint appears only in demo mode.
- Real mode is default on every load. Demo is fixed synthetic scenario, never mixed with real features.
- PWA manifest and a network-only service worker navigation fallback for offline use; do not cache or prefetch provider tiles. No genuinely offline map or observations.
- No backend, registration, prediction, pricing, routing or CV in v0.1.
- The first initialization commit contains only README; founder expressly approved this so a feature branch/PR can exist.

### 0.6.9 — Parking-first public UI
The camera registry is engineering input, not a product layer. The public interface displays geographic parking facilities and automatically received recent parking observations; it does not offer camera viewing links or pretend that camera coordinates are parking coordinates. Use a real raster street map fallback for non-WebGL devices. No invented vacancy; aggregate integration is optional and default Moscow readings are empty until an authorized persistent collector is configured.
