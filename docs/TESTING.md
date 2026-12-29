# v0.1 validation checklist

Run from apps/web: `npm ci && npm test && npm run build`.

Automated unit tests cover:
- tile-based real data cannot assert availability,
- invalid coordinates and non-parking POIs are rejected,
- synthetic fixtures are isolated,
- past versus unknown status labels and missing timestamps.

Local Chromium production smoke test (network enabled) exercised the nested `/parque/` path, rendered actual OSM parking POIs in the initial Moscow view (48 visible in a 1280 × 820 viewport during testing), selected a real facility, switched to the eight-space demo and checked a simulated observation detail, toggled availability, returned to real mode, and checked the 390 × 844 mobile viewport without horizontal overflow. This is a point-in-time visual/browser test, not a coverage statistic or a cross-device guarantee.

Manual acceptance after deployment:
- Open Pages URL on desktop and a physical phone.
- Pan/zoom anywhere; zoom to street level to see mapped facilities where available.
- Select a real map marker; source and availability unknown are visible.
- Toggle each layer and verify that real mode cannot display demo data.
- Enter Demo; inspect free, occupied, unknown and fictional footprint, then return to real.
- Request location, verify allowed and denied states; check browser map traffic is limited to the chosen view.
- Add to Home Screen if supported. Verify offline notice, then reconnect.
- Confirm map credits remain legible. Check browser console for errors.

Physical iOS/Android PWA installation and real-device geolocation have not yet been verified. No occupancy validation or CV accuracy testing is claimed.

### 0.6.9 regression
Clean root desktop/mobile and disabled-WebGL tests exercise the built app against a deterministic vector POI fixture (never distributed as live data). Assert clickable mapped parking, absence of all camera/source-link UI and all-unknown observation markers, and automatic display of a fresh aggregate without user interaction. Unit tests reject stale, invalid and undetermined readings and unregistered free positions. The collector test verifies sanitized output and expiry. A separate live map tile check decoded 120 real mapped parking POIs in one central Moscow z14 tile; not a capacity count.
