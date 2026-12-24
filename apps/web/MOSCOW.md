# Moscow discovery · 24 Dec 2026

## Data and architecture decision

Keep Moscow observations unknown. The static Pages site ships only zone facts, aggregate research results and links. No new backend, keys, payments or user coordinates. No stream addresses, tokens, frames, model weights, faces or plates in the repository. The English UI retains original geographic names. Open #parking, #cameras or #satellite in a fresh tab.

- [Moscow Transport](https://transport.mos.ru/parking/aboutparking/perehvaty) tables 2 and 3. Record district, zone and location facts, normalize whitespace and shorten transit names. Check 113 plus 18 on-street entries, 130 distinct zone strings. This dated index requires manual refresh. No prices, capacity or availability implied. Third-party OpenStreetMap search is user initiated and approximate. Confirm terms before expanding to bulk re-use.
- NASA Earthdata GIBS Terra MODIS corrected reflectance, true color, geographic WMS bbox 36.7,55.1,38.1,56.1. Load only when selected. The browser contacts NASA. June 1, 2026 returned visible regional imagery. Dec 18, 22 and 23 samples were black and rejected. The region includes areas outside city limits. No single-car inference. [Worldview](https://worldview.earthdata.nasa.gov/).
- Public directory samples from [overview](https://camrealtime.ru/moskva/), [city](https://camrealtime.ru/kamery-goroda-moskva-onlajn/), [other](https://camrealtime.ru/interesnye-kamery-goroda-moskva-onlajn/) and [construction](https://camrealtime.ru/zhilye-kompleksy-moskvy-kamery-onlajn/). 59 distinct iframe URLs including irrelevant views. HTTP responses 46 OK, 5 forbidden, 2 missing, 6 unavailable. Separately probe 49 distinct public HLS links and two player playlists. Groups overlap. One segment decoded per successful URL. 37 yielded images, two playlist only, 12 failed. Neither neighboring cameras nor repeated views were deduplicated geographically. A decoded frame can be stale or fogged. One preview carried a 2022 date. MosDay and SCS returned checks, GeoCam and Holme failed in this environment. No attempt to bypass restrictions. One-time local visual research only. No open redistribution or ongoing automated access rights confirmed. Do not connect a feed or store frames for training without clearance.

## Moscow model probe

Rebuilt locally using the PR 5 vision pipeline on verified CNRPark camera A. ExtraTrees 100 trees, seed 42, plus train_full.py CPU PyTorch 10 epochs each. No Moscow training. Classify <=0.25 free, >=0.75 occupied, otherwise abstain. Manual selections from four views, no proven empty bays. No inference about parking legality. Positive samples include vehicles on the road. The following are output labels in sample order, O occupied, F free, ? abstention.

|Directory label | Vehicle crops | Road controls |
|---|---:|---:|
|Serebryakova 11 (night preview, time unknown)|8|0|
|Salaryevo Park (overlay 14:39:56, repeat 14:40:50)|8|4|
|Volokolamskoye 97 (City Bay)|8|0|
|Green Park|4|4|

Order per row vehicles then road. Only the initial frame of each view was scored.

```
OOOOOOOOOOOOOOOOO?FFOOOOOOOOOOOO?FFF
OOO?OOOOOOOOOOO?O???OOOOOO?OOOOOO?O?
OO??OOOOOOOOOOOOOFFFOOOOOOFFOOOOFFFF
```

Rows are ExtraTrees, MobileNetV3 Small and ResNet18. ResNet18 called two vehicle patches free. Background controls are outside the training distribution. This is a smoke test with correlated handpicked crops, not an accuracy benchmark. Require known geometry, confirmed timestamps, independently labelled empty and occupied spaces across weather and times of day, and source permission before map promotion.

## HLS probe inventory

Local probe IDs and directory labels. Status frame means one decoded image. HLS means playlist only. IDs are local to this audit.

~~~
0 frame 1-я улица Ямского Поля
1 frame Небоскрёбы Красная пресня
2 frame Башня «Восток», Москва-Сити
3 403 no HLS Клубный дом «Обыденский №1
4 HLS Бутырская улица
5 frame Сельскохозяйственная улица 35
6 frame Волоколамское шоссе 97
7 frame улица Дубининская 65
8 frame улица Адмирала Макарова
9 frame улица Минская 1
10 frame 3-й Силикатный проезд
11 frame Ильменский проезд 14
12 503 no HLS Улица Нижегородская, ТТК
13 503 no HLS ул. Академика Скрябина
14 frame Набережная «Сити Бэй»
15 frame Набережная «Сити Бэй»
16 frame Набережная «Сити Бэй»
17 frame 2-я Хуторская улица
18 frame Покровское-Стрешнево
19 403 no HLS Москва Мытищи, МКАД 93-й км
20 403 no HLS Москва Мытищи, Ярославское шоссе
21 frame Офисный комплекс «СЕТ»
22 404 no HLS Офисный комплекс «СЕТ»
23 frame Офисный комплекс «СЕТ»
24 404 no HLS Жилой комплекс «Форум»
25 frame Жилой комплекс CityZEN
26 frame Жилой комплекс City Bay
27 frame Жилой комплекс City Bay
28 frame Жилой комплекс City Bay
29 frame Жилой комплекс City Bay
30 404 no HLS ЖК «Павелецкая Сити»
31 404 no HLS Жилой комплекс «Фили Сити»
32 frame Жилой комплекс «MOD»
33 frame Жилой комплекс «MOD»
34 frame Жилой комплекс «MOD»
35 frame Апарт комплекс  «SLAVA»
36 404 no HLS Жилой комплекс «Селигер Сити»
37 frame Жилой комплекс JOIS
38 503 no HLS Жилой комплекс «Никольские луга»
39 503 no HLS Жилой квартал «Саларьево парк»
40 frame Жилой квартал «Саларьево парк»
41 frame Новая Москва. Жилой комплекс «Бунинская набережная»
42 frame Новая Москва. Жилой комплекс «Бунинская набережная»
43 frame Жилой квартал «Грин Парк»
44 frame Москворечье-Сабурово. Жилой комплекс «Москворечье»
45 HLS Жилой комплекс «Чистые Пруды»
46 frame ЖК «Файв Тауэрс»
47 frame Новая Москва. Жилой квартал «Филатов Луг»
48 frame Новая Москва. Жилой квартал «Филатов Луг»
49 frame Yandex 0
50 frame Yandex 1
~~~

## 0.4 · Personal camera mode

The deployed interface accepts one allowlisted user-supplied HLS address (Connect a parking camera or a camera URL fragment). A fingerprint restricts requests to the calibrated source. No default feed, proxy, recordings, credentials, analytics or public stream redistribution. Disconnect to clear the fragment. Use only for permitted personal viewing. A URL fragment is visible in the browser history and to anyone with that link. The camera CDN sees ordinary network requests. Viewing works without authentication and without a fee. The public player in the construction directory listed the second Salaryevo Park view. No permission for republishing video, collecting a training dataset or running a central continuous service was established.

Three full 1920×1080 Salaryevo frames and three Green Park frames passed through the PR 5 crop pipeline with the original CNN, MobileNetV3 Small and ResNet18, trained on CNRPark A. The two views are not interchangeable. Green Park lacked a reliable row. On the first Salaryevo frame, 8/8, 8/8 and 7/8 preselected vehicle patches respectively exceeded .75. The first two models also fired on a road control. No empty-bay accuracy estimate. Review day, night, snow, camera drift and confirmed departures before adding free states. See [CNRPark](https://cnrpark.it/) by Amato et al., Pisa 2015, and [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Only quantized CNN parameters ship. No dataset images or observation records ship.

A dedicated worker processes two full decoded frames using fixed image regions, without general object detection. Require resolution, street alignment, vertical contrast and CNN score >= .95 twice. Unknown on abstention, unavailable time, expiry after 90 seconds or failure. An area badge summarizes the eight sampled positions, not exact stalls or total capacity. Area center is approximate based on the [development](https://orvista.ru/moskva/salarevo-park/). Center is intentionally hidden above zoom 15. The HLS program timestamp is a stream timestamp. It cannot prove capture time. Stop when hidden. Retry after failures. No inference on NASA GIBS VIIRS NOAA-20 imagery. Try the latest three UTC dates hourly while the satellite panel is open, skip blank responses.
