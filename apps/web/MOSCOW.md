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
