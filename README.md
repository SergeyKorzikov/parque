# parque

Global parking discovery and last-known availability. A zero-cost, data-first prototype.

## v0.1 — Foundation

An English-language, dark, mobile-first PWA with an interactive global MapLibre map. Real mode displays OpenStreetMap parking **facilities** from OpenFreeMap vector tiles, not verified parking spaces, access rights, capacity, or actual vacancy. The initial view is Moscow solely as a convenient example; pan anywhere on the map. No real occupancy observations or CV results are connected yet.

Demo mode is a strictly separate synthetic scenario showing eight fictional spaces and an illustrative coverage footprint. It must not be used for parking decisions. The demo statuses describe simulated past states, not current availability.

## Run locally

Prerequisites: Node.js 22.12+ (Node 24 recommended), npm, an internet connection and a WebGL-capable browser.

```sh
cd apps/web
npm ci
npm run dev
```

```sh
npm test
npm run build
npm run preview
```

Production output: `apps/web/dist/`. The build uses a relative base path to support project Pages URLs.

## GitHub Pages

1. In this public repository, open **Settings → Pages → Build and deployment → Source → GitHub Actions**.
2. Merge the reviewed pull request to `main`. The Pages workflow runs tests and builds the static application; a separate deployment job publishes only from `main`.
3. Inspect the workflow's deployment URL. The expected project Pages URL is `https://sergeykorzikov.github.io/parque/` (not live until deployment succeeds).

PRs run CI but never deploy. To retry a deployment use **Actions → Deploy GitHub Pages → Run workflow** from `main`.

This prototype uses no paid API, backend, secrets, account or billing. Only the public map provider receives map requests; location is requested on explicit user action and is not retained or transmitted by parque. The map needs internet access. The service worker provides an offline notice, not offline tiles or availability.

## Source of truth

- [Development instructions](AGENTS.md)
- [Product and technical decisions](docs/DECISIONS.md)
- [Architecture and limitations](docs/ARCHITECTURE.md)
- [Data registry / practical source audit](docs/DATA_SOURCES.md)
- [Observation interchange schema](schemas/parking-observation.schema.json)
- [Test and manual acceptance checklist](docs/TESTING.md)

Basemap attribution: OpenFreeMap · © OpenMapTiles · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL). Data remains with the provider; no OSM tiles are bundled or bulk downloaded.

## v0.6.9 — Parking-first home

The Moscow landing page displays real mapped parking facilities at street scale, even on devices without WebGL (Leaflet street map). No camera viewing links, unconnected profiles, or all-unknown camera markers appear in the application. Parking discovery remains useful independently of live availability. Singapore's reported HDB availability remains separate.

Moscow polls the same-origin `observations.json` every 15 seconds. An authorized persistent collector may expose only the sanitized aggregate JSON at an HTTPS endpoint configured via the repository variable `PARQUE_MOSCOW_OBSERVATIONS_URL` before the Pages build. The endpoint must allow requests from the Pages origin and contain no credentials, streams, or raw images. Readings older than 90 seconds are removed. By default the published static file is empty: GitHub Pages cannot run the collector; no public live source is currently configured. Existing approved private browser sessions can still process matching feeds without any camera-link UI.
