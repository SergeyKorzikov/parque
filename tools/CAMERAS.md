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

## Expanded search · 0.6.1

Additional directories included [NovostroyCity](https://novostroycity.ru/novostroiki/webcams/zhk-metropolija), [Webcam Oko](https://www.webcam-oko.ru/veb-kamery-moskvy-onlayn-v-realnom-vr/), [World Cam](https://www.world-cam.ru/cams/moscow-webcam-online/), Vits and Webcamera24. Also inspected developer pages, residential management services, Park&Fly and outdoor commercial views. A listing, login prompt, static image or player shell does not establish access to live footage.

The combined initial and expansion batches returned 97 distinct URL strings in the HLS batches. Ten were excluded by provider checks. Of 87 attempted addresses, 57 yielded an image at least once, including one recovered on retry. Three images came from Novoye Pushkino outside Moscow. Eight more matched another view by both visual similarity and stream name. At most 46 candidate views remain. These are not 46 verified live parking cameras. Do not add these figures to the previous audit. No 1,000-stream claim.

Use python tools/moscow_catalog.py /private/review to gather candidates from four directories. Review location, terms and accessibility in candidates.json before running the same command with --sample. This is a subset of the sources reviewed manually. No guesses at device addresses, credentials or persistent storage on Pages.

The [Metropolia project listing](https://novostroycity.ru/novostroiki/juzhnoportovyj/zhk-metropolija) supplies an approximate complex center. YOLOX-S found two groups of four and three stationary vehicles across three separate frames on the second view. The worker checks the fixed Moscow clock, scene alignment and classifier agreement. A minute stamp is rounded down and expires after 90 seconds. Glare, changed views and unreadable digits can suppress readings. No individual bay coordinates or verified vacancies. Other views lacked a validated combination of row, location and capture time. Personal opt-in use only. No imagery or stream link is bundled.

## Persistent discovery and scheduled reports

The 1,000-stream goal is tracked in [DISCOVERY_PROGRESS.json](DISCOVERY_PROGRESS.json). Four individually documented live profiles form the conservative baseline. The 46-candidate upper bound is historical; it is not a confirmed-live count and must never be added to new batches. Append new unique confirmed views only with capture-time evidence, public source attribution, location, and independent duplicate review. Keep URL fingerprints and proof descriptions; never commit raw video, direct stream URLs, credentials or identifying footage.

The public repository uses standard GitHub-hosted runners (public-repository standard runner compute is included, see [GitHub billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)). The read-only discovery workflow rotates 11 public catalogue roots, checks robots rules, limits pages and time, and publishes a small sanitized report. It samples video only for previously reviewed map profiles, and checks new candidates separately before deployment. Failures, robots refusals and decoded frames without verified uniqueness or capture time do not increase the verified count. The workflow can be run manually, and the hourly schedule can be delayed by GitHub. Reports are retained for three days. New confirmed profiles and durable progress records still require review and a PR. No paid runner or service is configured.

To reproduce a batch with local dependencies installed:

    python tools/background_discovery.py --catalog 9 --pages 8 --out /tmp/discovery-report.json
    python -m unittest discover -s tools

The report is an input for the next discovery/review run. The scheduled workflow does not itself publish newly found camera links or claim parking availability.

### 25 Dec 2026 UTC, repeat live checks

Six HLS addresses from public Moscow listings were sampled locally. Two returned 404 and four decoded. In separate samples all four decoded views had advancing, current Moscow clock overlays and changed scenery outside the timestamp strip. They are distinct from the four existing map profiles. Their individually documented fingerprints and capture times are recorded in DISCOVERY_PROGRESS.json. This establishes a conservative total of eight verified unique Moscow live views (four of which are map profiles), and is not additive to the historical upper bound of 46.

The recovered Glory Square view visibly includes parked vehicle rows. YOLOX-S on the first full frame identified 74 vehicle-class detections across the scene; that count includes road traffic and is not an occupancy estimate. A second live frame was decoded; a third retrieval returned 503. No three-frame stationary-row validation, exact legal bay geometry, or permission for automatic parking processing was established. The three other verified Inetcom views are primarily road views. No additional parking profile is published for these four.

Official source [Inetcom City Observer](https://cameras.inetcom.ru/) describes public outdoor viewing. The provider homepage did not expose direct HLS links in the HTML, and explicit permission for automated parking analysis was not found. The [Moscow ECHD access document](https://www.mos.ru/upload/documents/files/6782/RDot0104202564-16-131_24.pdf#page=3) describes regulated permanent access and specific official public broadcasts; it does not establish a free bulk camera feed. Keep searching newly advertised public sources. The scheduled workflow passed the PR job and produced a sanitized report, and PR 13 was merged.

### 25 Dec 2026 UTC · daylight pass (0.6.2)

The catalog audit attempted 53 published HLS addresses. 31 decoded, 10 timed out, 7 returned 404, 4 returned 503, and 1 returned 403. These are address results rather than an independent-camera count. A repeated daylight sample and visual duplicate check confirmed eight additional distinct Moscow live views, increasing the conservative ledger from 8 to 16. They do not have useful parking rows (or an authorized processing arrangement) and are not additional live parking profiles. Source clock discrepancy, failure to decode, and a static/uncertain view never count toward the verified-live target. The actual full-frame YOLOX-S evaluation of six selected views showed false vehicle detections on roof structures and construction equipment; no new stationary parking rows were validated.

Two publicly advertised viewing pages are now selectable in Moscow's real map and list, separately from measurement markers. The approximate public landmark/complex center is used for map navigation, never device coordinates. Glory Square has previous evidence of current advancing timestamps and parking rows but no validated automatic occupancy or processing rights. The [Metropolia public viewing page](https://novostroycity.ru/novostroiki/webcams/zhk-metropolija) offered a second useful street-facing view: two decoded daytime frames showed a substantial row of vehicles, but no reliable absolute capture time. Thus both links open the provider's own page on user action only, with availability unknown and historical check date. No video is embedded, proxied, or bundled. Four opt-in measurement profiles remain. A duplicate area marker is hidden when an active measurement profile already represents Metropolia.

The catalog sampler now records the program timeline for the *selected* segment (including bounded duration extrapolation within one discontinuity epoch) and distinguishes absent, future, stale and recent playlist times. This is playlist evidence, not absolute proof of camera capture time. The 1,000-stream verification target remains outstanding.

### 25 Dec 2026 UTC · district expansion and daytime row calibration (0.6.3)

Searched all twelve historically used Moscow administrative district scopes individually, rather than treating a city-wide listing as twelve verified districts. Added explicitly published city/district and developer catalogue roots (34 roots total) and changed each scheduled batch from one root to five roots, capped at twelve pages per root. Cross-catalogue fingerprints are deduplicated in schema 2 reports, with separate search scope and reviewed-source sample results. New candidates still require actual live evidence, location, rights, and suitability. All twelve district-root probes were blocked by robots/access uncertainty in this execution environment (no circumvention). The Cam-World city listing advertised 48 entries, including duplicates and non-parking views, but robots/access prevented a scripted crawl. Search results for Troitsk in Chelyabinsk and region projects were excluded. [Cam-World city directory](https://cam-world.ru/geo/europe/russia/moskva), [GeoCam North district](https://www.geocam.ru/in/sao/), [GeoCam Troitsky district](https://www.geocam.ru/in/tao/), [Videocam public project listings](https://videocam.online/).

19 public catalogue/project page roots were checked under robots and request limits. Eight published public player pages were attempted (including IVideon and OBIT player pages). Nine explicitly advertised HLS addresses from the provider's three accessible player pages were sampled; three decoded, of which City Bay was already verified, and two previously unconfirmed distinct Moscow views demonstrated an advancing current clock on repeated samples: Symphony 34 and Seliger City, both distant/active construction panoramas without usable rows. Conservative verified total: **18**. These two do not add parking observations. Glory Square remained 503 across bounded retries. No protected/camera registry rows, player shells, or duplicate URLs count toward 1,000.

All four existing opt-in video sources returned frames in separate daylight rechecks, though some attempts timed out. Their reviewed night scene signatures rejected current winter daylight images (Pearson correlations approximately 0.10, 0.28, 0.32, -0.26 respectively). Fresh same-view daytime references were calculated from separate frames and added without weakening the 0.78 alignment threshold. Full-frame YOLOX-S on three separate current frames during 11:07–11:12 MSK found additional stationary rows at Metropolia and City Bay. After visual review, geometry deduplication and checking the exported classifier across all three frames, 13 new Metropolia positions and one City Bay position met the existing >=0.95 classifier and edge thresholds on every sample. One further City Bay candidate passed only two of three and was rejected. Current opt-in layouts now hold **38** observed image positions, formerly 24, across the same four profiles. No individual bay coordinate, legality or vacancy has been invented. Daylight signature banks and retry diagnostics address the observed grey-marker issue while unknown still expires safely. No raw frames or direct feeds are committed.

### Capture-clock recovery (0.6.4)

The 0.6.3 actual browser camera processor emitted fresh readings for Metropolia (20 of 20 likely occupied), Salaryevo Park (8/8), and Green Park (3/4); City Bay reported an unreadable capture clock despite a decoded scene. These were point-in-time readings, not a validated legal-space inventory. Fixed City Bay's white-on-snow timestamp recognition by testing multiple intensity thresholds per digit, adding an ambiguity margin, and independently recognizing the full date and minute before checking freshness. On five distinct captured daylight samples, the new reader accepted five current timestamps versus two with the earlier fixed threshold; all five were rejected when replayed with a simulated five-minute-old capture. Black, overexposed, truncated and stale inputs also have unit tests. The browser still needs two advancing frames, calibrated geometry, and model agreement; no time is synthesized for a missing clock.

### 25 Dec 2026 UTC · scaled public catalogue audit

A real scheduled run (51802886247) had only five roots and 38 pages, showing why a five-root rotation is too slow. The scheduler now checks the entire 55-root register (12 pages per root, six bounded workers, at most one active request per hostname and spacing between requests), including separate canonical city listing URLs, publicly advertised project pages, paginated Moscow city listings and embedded public players. No guessing device IDs, scanning IPs, or opening protected feeds. Expanded source families include [World-Cam city catalogue](https://world-cam.ru/cams/moscow-webcam-online/), [construction catalogue](https://hodstroitelstva.ru/spb/index.php/construction-photos), [SberCity official public progress](https://sbercity.ru/progress?camera=true), [public iCity listing](https://kudepstasochi.ru/veb-kamera-moskva-onlajn/zhk-moskvy), public city panoramas and seven explicit project pages. The 55 roots are catalogue entrance pages, NOT camera or parking counts. MosDay's advertised 264 cameras are explicitly an archive, and the city CCTV operator documents authorized-only access; neither count toward the target.

Schema 3 adds a separate, bounded two-playlist transport audit for explicitly advertised plain HTTPS HLS candidates on already reviewed streaming hosts, subject to robots access. At most 24 candidate fingerprints per run; media sequence and final segment identity must advance. No segment bytes are fetched by the candidate transport audit. An advancing manifest does not demonstrate actual live image, clock, location, uniqueness, suitability or rights, and never increments the verified stream count. Unknown streaming providers are hash-only review candidates; no request is made to them by the scheduled job. Only already reviewed opt-in profiles can be video-sampled automatically. Raw stream and player identifiers are not published.

The practical audit attempted 65 unique page URLs after dropping 30 fragment duplicates, 53 returned HTTP 200; 15 direct HLS addresses included archive/alias entries and four already-verified sources. Eight advertised player pages were checked; three accessible, six advertised HLS addresses. Seven newly considered allowed addresses were sampled twice: iCity decoded twice with advancing fresh on-frame time (19:54:31 and 19:56:17 MSK), the distinctive 1920×1080 scene changed outside the clock, and independent published location is Moscow. The other decoded panorama had only one decoded frame without a current clock. Several Inetcom feeds returned 503. Conservative verified unique total: **19**. iCity is a distant high-rise panorama with no reliable parking-row geometry; no new occupancy profile is published solely from public viewing. Existing four calibrated opt-in profiles and 38 positions remain unchanged.

All six HIDE/Setun player-discovered HLS addresses returned HTTP 404 on both sample attempts. The two publicly advertised EarthCam live aliases returned 404 and 403 respectively; archive alternatives are excluded.

### Actual whole-register run, 25 Dec 2026 UTC

The first full schema 3 execution at 16:57:36 UTC checked all 55 roots and 143 pages: 82 HTTP 200, 36 robots/access unavailable, 25 request errors. It found 24 deduplicated HLS address fingerprints (20 known provider candidates and four provider-review candidates). Twenty manifest probes yielded five advancing manifests and 15 robots/access unavailable; one of the five was a previously verified physical view. The four remaining addresses did not enter the verified live ledger just from transport evidence. Persisted sanitized fingerprints and statuses in `DISCOVERY_PROGRESS.json` so later checks can work from actual results. The updated audit also preserves public listing-page provenance without query tokens or direct player identifiers, and skips already verified live fingerprints in the new-candidate transport budget. All 19 independently confirmed views remain counted exactly once.

Follow-up: three advancing-address candidates could not be re-resolved because the public catalogue returned robots/access unavailable on the subsequent request. A fourth, the Moscow City Time Technology panorama, decoded two more distinct frames but still had no independent absolute capture timestamp, so is not counted as a verified current camera. Recovered all four Moscow project player pages explicitly advertised on Videocam's official homepage; three are already verified, and one new fingerprint independently resolved from the Citizen project listing. Citizen yielded two 1920×1080 frames with advancing current visible date/time 20:05:37–20:06:53 MSK and changes outside the clock. Its distinct construction panorama was added to the verified registry. **20 distinct confirmed views total.** Construction views do not demonstrate public parking geometry or available spaces, and no new automatic parking profile qualified. The Ufanet public list's Moscow/MO entries describe locations outside Moscow city limits, and the public ER-Telecom panorama portal did not allow a scripted audit on this run; neither is counted.

### 25 Dec 2026 UTC · additional provider sweep and wider rotation

Added eleven explicitly advertised Moscow catalogue/project entry points, bringing the search register to 66 roots. The scheduled job now rotates up to 60 roots with up to 24 page visits per root (formerly 12). This is a bounded search budget, not a count of verified streams. An in-run parsed-listing cache avoids redundant HTTP downloads across overlapping catalogues, while fresh media manifest requests remain uncached. Reports separately record unique listing pages checked. Added Moscow-only link traversal for [Podmoscowe](https://podmoscowe.ru/veb-kamery/moskva/) and [CamGuide](https://camguide.net/ru/europe/russia/moscow/), plus reviewed public player host navigation for Inetcom and RTSP.RU. No private, signed, guessed, or credentialed player URLs are followed. A listing whose host permits viewing but fails to expose a supported HLS stream is not counted as live; unknown providers remain in review-only status.

The separately checked public RTSP.RU parking-lot player page responded HTTP 200 but did not advertise a supported HLS address in its returned HTML. Actual live video, capture time and rights for parking processing are therefore unconfirmed. Additional source pages included Level Group projects, Moscow construction webcam listings, and NovostroyCity project pages. Three previously advertised HLS addresses at a new listing were discovery candidates only; the catalogue was unavailable for the follow-up transport check. The verification registry and four calibrated profiles are not increased by these findings.

Two actual local discovery batches checked 55 existing and 11 new roots: 199 and 94 page visits, respectively (293 combined, not necessarily unique pages). They returned 46 and 8 address fingerprints, **51 distinct after cross-batch deduplication**; ten already belonged to verified views. The 26 manifest-attempt results included five advancing manifests. One is outside Moscow, one is the previously unresolved timestamp-free panorama, and three Moscow candidate views failed the follow-up listing/manifest resolution. Two explicitly advertised Mytishchi addresses returned 404 and are outside the city. Three HLS addresses from the publicly advertised Izmailovsky Park construction listing underwent an additional manual transport-only audit: two failed to advance and one was not an open live playlist. No new distinct live view or automatic parking measurement qualified. Sanitized candidate and per-batch records are in the durable discovery ledger for follow-up. Confirmed total remains 20; map profiles and approximate layout positions remain 4 / 38.
