"""Bounded discovery batches for GitHub Actions; publish only non-image summaries.

A catalogue listing is never counted as a verified camera. Only already
reviewed profile fingerprints can be video-sampled automatically on Actions.
New sources require independent location, distinctness and permission review.
"""
from collections import Counter, deque, defaultdict
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from urllib.parse import parse_qs, urlunsplit
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser
import argparse
import json
import re
import time
import requests
from bs4 import BeautifulSoup
from catalog import PAGES, INDEX, allowed, sample, sample_image
from moscow_catalog import ROOTS, parse
from public_players import discover_media, PLAYER_HOSTS as ADAPTER_HOSTS, VIEW_ONLY, clean
import xml.etree.ElementTree as ET

HOD = 'https://www.hodstroitelstva.ru/spb/construction-photos'
ZEL = 'https://camrealtime.ru/zelenograd-veb-kamery/'
# District entry points verified as public catalogue pages; district labels
# describe the search scope, NEVER the geolocation of an individual feed.
DISTRICT_ROOTS = {
    'CAO': 'https://www.geocam.ru/in/tcao/sights/',
    'SAO': 'https://www.geocam.ru/in/sao/',
    'SVAO': 'https://www.geocam.ru/in/severny-district/',
    'VAO': 'https://www.geocam.ru/in/vao/',
    'YUVAO': 'https://www.geocam.ru/in/yuvao/squares/',
    'YUAO': 'https://www.geocam.ru/in/yuao/city-views/',
    'YUZAO': 'https://www.geocam.ru/in/yuzao/',
    'ZAO': 'https://www.geocam.ru/in/mozhaysky-district/',
    'SZAO': 'https://www.geocam.ru/in/szao/',
    'ZELAO': ZEL,
    'TAO': 'https://www.geocam.ru/in/tao/',
    'NAO': 'https://www.geocam.ru/in/nao/',
}
CAM_WORLD = 'https://cam-world.ru/geo/europe/russia/moskva'
CARSAPA = 'https://carsapa.ru/camera/moscow/'
WEBCAMERA24_MOSCOW = 'https://webcamera24.com/ru/countries/russia/moscow/'
WEBCAMERA24_DISTRICTS = {'vao','zao','nao','sao','tcao','yuvao','yuzao','yuao'}
VENDOR = 'https://videocam.online/'
ADDITIONAL_ROOTS = [
    CAM_WORLD, 'https://gidcam.ru/city/moscow',
    'https://webcamworld.ru/city/ru/moscow/',
    'https://mosfo.ru/web-cam.html',
    VENDOR, 'https://mirapolis.city/',
    'https://business.level.ru/projects/vojkovskaya/',
    'https://mosco.life/progress',
    'https://riverpark-kutuzovskiy.ru/info/onlinecam/',
    'https://lunar.moscow/construction',
    'https://novostroycity.ru/novostroiki/webcams/moskva-a101',
    'https://novostroycity.ru/novostroiki/webcams/dom-v-kuskovo',
    # Canonical public catalogue and player pages (not guessed camera IDs).
    'https://world-cam.ru/cams/moscow-webcam-online/',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/285-level-streshnevo-webcams-online-the-official-web-camera-broadcast-moscow-streshnevo-tushino',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/306-d1-webcams-online-the-official-web-camera-broadcast-moscow-dmitrovskaya',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/270-moskvoreckij-webcams-online-tuchkovo',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/281-hide-webcams-online-the-official-web-camera-broadcast-moscow-ttk-ramenka-hide',
    'https://kudepstasochi.ru/veb-kamera-moskva-onlajn/zhk-moskvy',
    'https://cameras.inetcom.ru/',
    'https://www.skylinewebcams.com/en/webcam/russia/central-federal-district/moscow.html',
    'https://www.earthtv.com/en/webcam/moscow-city-center',
    'https://www.earthcam.com/world/russia/moscow/?cam=moscow',
    'https://zilartmoscow.com/hod-stroitelstva/',
    'https://business.level.ru/projects/lesnoy/',
    'https://sbercity.ru/progress?camera=true',
    'https://novostroycity.ru/novostroiki/webcams/river-park',
    'https://novostroycity.ru/novostroiki/webcams/klubnyj-dom-na-sretenke',
    'https://novostroycity.ru/novostroiki/webcams/domashnij',
    'https://novostroycity.ru/novostroiki/webcams/rodnoj-gorod-oktjabrskoe-pole',
    'https://novostroycity.ru/novostroiki/webcams/zhk-pokolenie',
    'https://novostroycity.ru/novostroiki/webcams/zhk-skandinavija',
    'https://novostroycity.ru/novostroiki/webcams/luchi',
    # Additional public catalogue pages and developer listings located in the 25 Dec audit.
    'https://podmoscowe.ru/veb-kamery/moskva/',
    'https://podmoscowe.ru/veb-kamery-moskvy-na-karte/',
    'https://camguide.net/ru/europe/russia/moscow/',
    'https://novostroycity.ru/novostroiki/webcams/zhk-life-mitinskaja-ecopark',
    'https://novostroycity.ru/novostroiki/webcams/zhk-belye-nochi',
    'https://hodstroitelstva.ru/spb/index.php/webcams/246-profit-web-camera-online-the-official-webcam-granelle-profit',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/304-aviatika-dom-webcams-online-construction-progress-moscow-aviatika',
    'https://hodstroitelstva.ru/spb/index.php/webcams/225-skazochnyj-les-svetlyj-mir-web-camera-online-seven-suns-webcams-skazochnyj-les',
    'https://business.level.ru/projects/zvenigorodskaya/',
    'https://level.ru/projects/paveletskaya-city/',
    'https://level.ru/projects/michurinskij-komfort/',
    # Developer public broadcast pages, not enumerated camera endpoints.
    'https://slava-moscow.com/progress?type=broadcast',
    'https://www.mr-group.ru/projects/cityzen/',
    'https://izm-park.ru/progress/',
    'https://citypark.500006.ru/',
    'https://thefive.moscow/',
    'https://mih.rg-dev.ru/novaya-glavnaya',
    'https://vp.moscow/progress',
    'https://riverpark-kutuzovskiy.online/info/onlinecam/',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/280-slava-webcams-online-the-official-web-camera-broadcast-moscow-leningradsky-prospekt-slava-apart',
    'https://camguide.net/ru/europe/russia/moscow/',
    'https://www.spotcameras.com/en/cams/Europe/Russia/5222-Moscow-iVideon-Russia',
    'https://overlookcams.com/cam/moscow/',
    # 29 Dec: public parking-oriented catalogue leads, not camera endpoints.
    'https://mosday.ru/webcam/',
    'https://webcams.org.ru/moscow.htm',
    'https://webcam.scs.com.ua/en/europe/russia/moscow/pavilion4p/',
    'https://webcam.scs.com.ua/en/europe/russia/moscow/kashirskoe/',
    'https://worldviewstream.com/webcams/europe/russia/moscow/moscow-red7',
    'https://www.geocam.ru/online/pribrezhnyy-proezd-2/',
    'https://www.geocam.ru/en/online/taganskaya-square/',
    'https://www.geocam.ru/en/in/levoberezhny/',
    'https://en.youwebcams.org/location/moscow/',
    'https://www.geocam.ru/online/citybayemba/',
    'https://www.geocam.ru/online/citybay-1/',
    'https://www.geocam.ru/online/citybay11/',
    # Public traffic and project catalogues reviewed on 29 Dec; no camera IDs guessed.
    CARSAPA, WEBCAMERA24_MOSCOW,
    'https://webcam-online.net/r/evropa/rossiya/moskva',
    'https://eramoscow.ru/hod-stroitelstva/',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/273-life-varshavskaya-webcams-online-broadcast-moscow-life',
    'https://hodstroitelstva.ru/spb/index.php/construction-photos/296-afi-tower-co-living-webcams-online-the-official-web-camera-broadcast-afi-tower-moscow',
    'https://www.hodstroitelstva.ru/spb/index.php/construction-photos/311-level-yuzhnoportovaya-webcams-online-the-official-web-camera-broadcast-moscow-yuzhny-port',
    'https://www.hodstroitelstva.ru/spb/index.php/construction-photos/312-level-michurinskij-webcams-online-the-official-web-camera-broadcast-moscow-michurinskij',
    'https://business.level.ru/projects/paveletskaya-city/',
    'https://cdn.business.level.ru/projects/seligerskaya/',
    # Project owner public broadcast listings, audited separately after 0.6.8.
    'https://kvartal-maryino.ru/',
    'https://kurkino15.ru/construction',
    'https://domdau.moscow/construction',
    'https://very-botsad.ru/',
    'https://varshavskaya.life/construction/korpus-photo',
    'https://gk-osnova.ru/gorbunova/hod-stroitelstva',
    'https://gk-osnova.ru/nametkin-tower/hod-stroitelstva',
    'https://gk-osnova.ru/mirapolis/hod-stroitelstva',
    'https://sbercity.ru/progress',
    'https://sevensuns.ru/projects/station-l/',
    'https://sevensuns.ru/projects/skazochniyles/',
    'https://station-l.ru/progress/',
    'https://u2.moscow/progress',
    'https://kvartalkotelniki.ru/kantemirovsky/',
]
SOURCES = list(dict.fromkeys([*PAGES, INDEX, *ROOTS, HOD, ZEL,
                            *DISTRICT_ROOTS.values(), *ADDITIONAL_ROOTS]))
SCOPES = {url: district for district, url in DISTRICT_ROOTS.items()}
PROFILE_FILE = Path(__file__).resolve().parents[1] / 'apps/web/src/views.ts'
LEDGER_FILE = Path(__file__).with_name('DISCOVERY_PROGRESS.json')
USER_AGENT = 'parque-public-catalog-check/1.0'
MAX_BYTES = 5_000_000
MAX_PAGES = 40
MAX_ROOTS = 60
MAX_WORKERS = 6
MAX_CANDIDATE_PROBES = 48
WORLD_PATH = '/cams/moscow-webcam-online/'
PLAYER_HOSTS = {'videocam.online', 'open.ivideon.com', 'video.enforta.ru', 'rtsp.me', 'monitoring.timetechnology.ru', 'cameras.inetcom.ru', 'rtsp.ru'}
HOD_HOSTS = {'www.hodstroitelstva.ru', 'hodstroitelstva.ru'}


def canonical(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ''))


def key(s):
    return sha256(s.encode()).hexdigest()


def public_hls(url):
    """Explicitly advertised plain HTTPS HLS URL, no auth or VOD."""
    return bool(clean(url,url) and urlsplit(url).path.lower().endswith('.m3u8'))


def extract_all(url, html):
    """Public links and typed media declarations; no player JS execution."""
    links, _ = parse(url, html)
    media = {r.url:r for r in discover_media(url,html)}
    # Do not let anchors, sort variants or aliases consume the page budget.
    links = {canonical(u) for u in links if not (urlsplit(u).hostname in ('world-cam.ru','www.world-cam.ru') and 'param=' in urlsplit(u).query)}
    host = urlsplit(url).hostname
    soup = BeautifulSoup(html, 'html.parser')
    for a in soup.select('a[href]'):
        u = urljoin(url, a['href']).split('#')[0]
        if host == 'youwebcams.org' and re.fullmatch(r'https://youwebcams\.org/moskva/[^/?#]+/', u):
            links.add(u)
        if host == 'cam-world.ru' and re.fullmatch(r'https://cam-world\.ru/cams/[^/?#]+', u):
            title = a.get_text(' ', strip=True)
            # Only advertised HLS entries with an outdoor/transport description.
            if 'HLS' in title and any(term in title.lower() for term in
                    ('жилой', 'жилого', 'жк', 'площадь', 'улица', 'улиц', 'проезд',
                     'шоссе', 'проспект', 'строитель', 'пересеч', 'парк')):
                links.add(u)
        if host == 'www.geocam.ru' and re.fullmatch(r'https://www\.geocam\.ru/(online|en/online)/[a-z0-9-]+/', u):
            title = a.get_text(' ', strip=True).lower()
            if any(term in title for term in ('парков', 'площадь', 'улиц', 'проспект',
                     'шоссе', 'стройк', 'панорам', 'жк', 'комплекс')):
                links.add(u)
        if url == VENDOR and urlsplit(u).hostname == 'videocam.online' and urlsplit(u).path == '/Object/mrgroup.php':
            # The provider explicitly advertises project viewing pages here.
            # Reject links from outside the Moscow entries and never guess IDs.
            card=a.find_parent('div', class_='elementor-container')
            if card is not None and card.get_text(' ',strip=True).startswith('Москва '):
                links.add(u)
        target=urlsplit(u)
        if host == 'carsapa.ru' and target.hostname == host and not target.query and re.fullmatch(r'/camera/moscow/\d+/',target.path):
            # Published detail links only. Legacy Flash pages are not video evidence.
            links.add(u)
        if host == 'webcamera24.com' and target.hostname == host and not target.query:
            title = a.get_text(' ',strip=True).lower()
            district = re.fullmatch(r'/ru/countries/russia/([a-z]+?)/',target.path)
            if district and district[1] in WEBCAMERA24_DISTRICTS:
                links.add(u)
            elif re.fullmatch(r'/ru/camera/russia/[^/]+/',target.path) and any(term in title for term in ('улиц','проспект','шоссе','площад','бульвар','проезд','комплекс','перекрест','набереж','панорам')) and not any(term in title for term in ('подольск','котельник','область','додо','студи','ресторан','магазин','салон','мечеть','церков','собор','кафе')):
                links.add(u)
        if host == 'podmoscowe.ru' and target.hostname == host and not target.query:
            title = a.get_text(' ', strip=True).lower()
            if target.path == '/veb-kamery/moskva/' or re.fullmatch(r'/veb-kamery/moskva/page/\d+/',target.path):
                links.add(u)
            elif re.fullmatch(r'/veb-kamery-moskvy-[a-z0-9-]+/',target.path) and any(term in title for term in
                    ('улиц','район','площад','панорам','шоссе','проспект','парков','жк','перекр','набереж','проезд')):
                links.add(u)
        if host == 'camguide.net' and target.hostname == host and not target.query and re.fullmatch(
                r'/ru/europe/russia/moscow/[a-z0-9-]+/',target.path):
            links.add(u)
        if host in ('world-cam.ru', 'www.world-cam.ru') and target.hostname in ('world-cam.ru','www.world-cam.ru') and target.path.startswith(WORLD_PATH):
            query=parse_qs(target.query)
            if re.fullmatch(r'/cams/moscow-webcam-online/[^/]+/',target.path) and not query:
                links.add(u)
            elif target.path==WORLD_PATH and set(query)=={'SECTION_CODE','PAGEN_1'} and query['SECTION_CODE']==['moscow-webcam-online'] and re.fullmatch(r'\d{1,3}',query['PAGEN_1'][0]):
                links.add(u)
        if host in HOD_HOSTS and target.hostname in HOD_HOSTS and re.fullmatch(r'/spb/(?:index\.php/)?(?:construction-photos|webcams)/\d+-[a-z0-9-]+/?', target.path):
            # Follow explicitly linked Moscow listings; exclude other regions at review.
            links.add(u)
        if host=='www.earthtv.com' and target.hostname==host and target.path=='/en/webcam/moscow-city-center/live-stream':
            links.add(u)
        if host=='www.skylinewebcams.com' and target.hostname==host and target.path.endswith('/moskva-river.html'):
            links.add(u)
    # Public player pages on already reviewed hosts may be fetched as ordinary
    # HTML. Other platform embeds remain review-only, not followed or scraped.
    for ref in media.values():
        if ref.kind=='player' and urlsplit(ref.url).hostname in PLAYER_HOSTS:
            links.add(ref.url)
    # Only reviewed links can enter the crawl; reject tokens, userinfo, etc.
    links={u for u in links if clean(u,u,query=True)}
    return links, media


def extract(url,html):
    """Compatibility helper for the earlier manual HLS audit."""
    links,media=extract_all(url,html)
    return links,{u for u,r in media.items() if r.kind=='hls'}


class PublicCatalog:
    """Follow reviewed hosts and respect robots rules; no guessed endpoints."""
    def __init__(self):
        self.robots = {}
        self.robots_status = {}
        self.last = {}
        self.locks = defaultdict(Lock)
        self.robots_locks = defaultdict(Lock)
        self.guard = Lock()
        self.listing_cache = {}
        self.listing_locks = defaultdict(Lock)

    def fetch_listing(self, url):
        """Cache parsed public links for this run, never live manifests or HTML bodies."""
        identity=canonical(url)
        with self.guard:
            lane=self.listing_locks[identity]
        with lane:
            if identity not in self.listing_cache:
                status,body=self.fetch(identity)
                links,feeds=extract_all(identity,body) if status==200 else (set(),{})
                self.listing_cache[identity]=(status,links,feeds)
            return self.listing_cache[identity]

    def get(self, url, limit):
        domain = urlsplit(url).netloc.removeprefix('www.')
        with self.guard:
            lane=self.locks[domain]
        # One request per host at once, even when multiple roots share a provider.
        with lane:
            elapsed = time.monotonic() - self.last.get(domain, 0)
            if elapsed < 1.5:
                time.sleep(1.5 - elapsed)
            self.last[domain] = time.monotonic()
            status,body=self._get(url,limit)
            # A single bounded retry on transient network errors (not access
            # denials or rate limits). Retry-After is honored by not retrying.
            if status in ('request-error',502,503,504):
                time.sleep(2)
                self.last[domain]=time.monotonic()
                status,body=self._get(url,limit)
            return status,body

    def _get(self, url, limit):
        try:
            with requests.get(url, headers={'User-Agent': USER_AGENT},
                              timeout=(5, 12), stream=True, allow_redirects=False) as response:
                if response.status_code in (301,302,303,307,308):
                    return response.status_code,response.headers.get('Location','')
                if response.status_code in (502,503,504) and response.headers.get('Retry-After'):
                    return 'server-retry-after',''
                if response.status_code != 200:
                    return response.status_code, ''
                data = bytearray()
                for block in response.iter_content(65536):
                    data.extend(block)
                    if len(data) > limit:
                        return 'too-large', ''
                return 200, data.decode('utf-8', 'replace')
        except requests.RequestException:
            return 'request-error', ''

    @staticmethod
    def same_canonical_host(a,b):
        return urlsplit(a).hostname.removeprefix('www.')==urlsplit(b).hostname.removeprefix('www.')

    def permitted(self,url):
        if not clean(url,url,query=True):return False
        u=urlsplit(url)
        with self.guard:
            robot_lane=self.robots_locks[u.netloc]
        with robot_lane:
            if u.netloc not in self.robots:
                origin=f'https://{u.netloc}/robots.txt'
                status,body=self.get(origin,500_000)
                # Respect ordinary same-site HTTPS canonical redirects, including
                # www, but never follow redirects to an unrelated provider.
                if status in (301,302,303,307,308):
                    target=clean(origin,body)
                    if target and self.same_canonical_host(origin,target) and urlsplit(target).path=='/robots.txt':
                        status,body=self.get(target,500_000)
                rp=RobotFileParser()
                if status==200:rp.parse(body.splitlines())
                elif status==404:rp.parse(['User-agent: *','Disallow:'])
                else:rp.parse(['User-agent: *','Disallow: /'])
                self.robots[u.netloc]=rp
                self.robots_status[u.netloc]=str(status)
        return self.robots[u.netloc].can_fetch(USER_AGENT,url)

    def fetch(self,url):
        if not clean(url,url,query=True):return 'unreviewed',''
        for _ in range(3):
            if not self.permitted(url):return 'robots-or-unavailable',''
            status,body=self.get(url,MAX_BYTES)
            if status not in (301,302,303,307,308):return status,body
            target=clean(url,body,query=True)
            # The redirected page must independently pass its robots rules.
            if not target or not self.same_canonical_host(url,target) or target==url:
                return 'redirect-unreviewed',''
            url=target
        return 'redirect-limit',''


def safe_listing(page,root):
    """Keep the public listing, not a player ID, stream URL, or any query token."""
    p=urlsplit(page)
    if p.hostname in ADAPTER_HOSTS or p.hostname in VIEW_ONLY or p.path=='/js/player/playerjs.html' or p.path.endswith(('.m3u8','.mpd','.mjpeg','.mjpg')):
        p=urlsplit(root)
    return urlunsplit((p.scheme,p.netloc,p.path,'',''))


def batch(root, browser, reviewed, limit=MAX_PAGES, video_check=False, cycle=0, transient=None):
    queue = deque([root])
    visited = set()
    statuses = Counter()
    discovered = {}
    while queue and len(visited) < limit:
        page = canonical(queue.popleft())
        if page in visited:
            continue
        visited.add(page)
        if isinstance(browser, PublicCatalog):
            status,links,feeds=browser.fetch_listing(page)
        else:
            status,html=browser.fetch(page)
            links,feeds=extract_all(page,html) if status==200 else (set(),{})
        statuses[str(status)] += 1
        if status != 200:
            continue
        pending = sorted(links - visited)
        # Rotate the first-layer queue so large catalogues cannot starve
        # the same tail of entries on every scheduled run.
        if page == root and pending:
            offset = cycle * max(1, limit - 1) % len(pending)
            pending = pending[offset:] + pending[:offset]
        queue.extend(pending)
        for feed,ref in feeds.items():
            fingerprint = key(feed)
            transport = ref.kind in ('hls','dash') and allowed(feed)
            status = ('candidate' if transport else 'provider-review') if ref.kind not in ('player','view-only') else 'player-review'
            entry = {
                'fingerprint': fingerprint,
                'provider': urlsplit(feed).hostname,
                'catalog': root,
                'public_listing': safe_listing(page,root),
                'kind':ref.kind, 'adapter':ref.adapter, 'status':status,
            }
            discovered.setdefault(fingerprint, (entry, feed))
            if transient is not None and (transport or fingerprint in reviewed and ref.kind in ('mjpeg','snapshot') and allowed(feed)):
                transient.setdefault(fingerprint, feed)
    result = []
    for fingerprint, (entry, feed) in sorted(discovered.items()):
        if entry.get('kind') in ('hls','mjpeg','snapshot') and fingerprint in reviewed and allowed(feed):
            entry['status'] = 'reviewed-profile'
            if video_check:
                check, frame = (sample(feed) if entry['kind']=='hls' else sample_image(feed,entry['kind'],browser))
                entry['sample_status'] = check['status']
                if frame is not None:
                    entry['width'] = check['width']
                    entry['height'] = check['height']
                    entry['playlist_timestamp'] = check.get('timestamp',False)
                    entry['playlist_time'] = check.get('playlist_time')
                    entry['playlist_time_status'] = check.get('playlist_time_status', 'absent')
                del frame
        result.append(entry)
    return {
        'catalog': root, 'pages_checked': len(visited),
        'page_statuses': dict(statuses), 'queue_remaining': len(set(queue) - visited),
        'candidate_addresses': sum(r['kind'] not in ('player','view-only') for r in result),
        'player_references':sum(r['kind'] in ('player','view-only') for r in result),
        'candidate_kinds':dict(Counter(r['kind'] for r in result)), 'candidates': result,
    }


def schedule_roots(hour, count, size=None):
    size = len(SOURCES) if size is None else size
    if not 1 <= count <= min(MAX_ROOTS, size):
        raise ValueError('invalid number of roots')
    return [((hour*count+i)%size, (hour*count+i)//size) for i in range(count)]


def merge_batches(batches):
    """Deduplicate addresses across catalogues; never increase verified count."""
    entries={}
    for report in batches:
        for row in report['candidates']:
            fp=row['fingerprint']
            if fp not in entries:
                entries[fp]={**row, 'catalogs':[row['catalog']], 'public_listings':[row.get('public_listing',row['catalog'])]}
            else:
                prev=entries[fp]
                if row['catalog'] not in prev['catalogs']:
                    prev['catalogs'].append(row['catalog'])
                listing=row.get('public_listing',row['catalog'])
                if listing not in prev['public_listings']:
                    prev['public_listings'].append(listing)
                if row.get('sample_status') or (row['status']=='reviewed-profile' and prev['status']!='reviewed-profile'):
                    catalogs=prev['catalogs']; listings=prev['public_listings']
                    prev.update(row,catalogs=catalogs,public_listings=listings)
    return {
        'catalog_batches': [{k:v for k,v in item.items() if k!='candidates'} for item in batches],
        'pages_checked': sum(item['pages_checked'] for item in batches),
        'candidate_addresses': sum(r.get('kind','hls') not in ('player','view-only') for r in entries.values()),
        'player_references': sum(r.get('kind') in ('player','view-only') for r in entries.values()),
        'candidate_kinds': dict(Counter(r.get('kind','hls') for r in entries.values())),
        'reviewed_sampled': sum('sample_status' in entry for entry in entries.values()),
        'candidates': sorted(entries.values(), key=lambda e:e['fingerprint']),
    }


def scan_plan(plan, browser, reviewed, pages, workers=MAX_WORKERS):
    """Parallel root lanes: no concurrent requests to the same host."""
    groups=defaultdict(list)
    for index,cycle in plan:
        groups[urlsplit(SOURCES[index]).hostname].append((index,cycle))
    def lane(items):
        result=[]
        for index,cycle in items:
            root=SOURCES[index]
            urls={}
            report=batch(root,browser,reviewed,pages,False,cycle,urls)
            report['search_scope']=SCOPES.get(root,'Moscow / location review required')
            report['cycle']=cycle
            result.append((index,report,urls))
            print(json.dumps({'root_index':index,'pages_checked':report['pages_checked'],'candidate_addresses':report['candidate_addresses'],'player_references':report['player_references'],'page_statuses':report['page_statuses']}),flush=True)
        return result
    with ThreadPoolExecutor(max_workers=workers) as pool:
        batches=[r for group in pool.map(lane,groups.values()) for r in group]
    by_index={i:(report,urls) for i,report,urls in batches}
    reports=[]; transient={}
    for index,_ in plan:
        report,urls=by_index[index]
        reports.append(report);transient.update(urls)
    return reports,transient


def manifest_snapshot(client,url):
    """Probe a public unencrypted playlist, not segments or camera devices."""
    for _ in range(3):
        if not allowed(url) or not public_hls(url):
            return 'unreviewed',None
        status,body=client.fetch(url)
        if status!=200:
            return str(status),None
        if not body.lstrip().startswith('#EXTM3U') or '#EXT-X-ENDLIST' in body or '#EXT-X-KEY' in body:
            return 'not-open-live',None
        items=[v.strip() for v in body.splitlines() if v.strip() and not v.startswith('#')]
        if not items:
            return 'empty',None
        if '#EXTINF' not in body:
            url=urljoin(url,items[0]);continue
        seq=re.search(r'(?m)^#EXT-X-MEDIA-SEQUENCE:(\d+)',body)
        if not seq:
            return 'no-sequence',None
        return 'media',(int(seq.group(1)),key(items[-1]))
    return 'nested',None


def probe_manifest_pair(client,url,wait=12):
    """Advancing HLS media sequence is transport evidence only, never proof of a live camera."""
    status,first=manifest_snapshot(client,url)
    if first is None:return 'first-'+status
    time.sleep(wait)
    status,second=manifest_snapshot(client,url)
    if second is None:return 'second-'+status
    if second[0]>first[0] and second[1]!=first[1]:return 'advancing-manifest'
    return 'not-advancing'


def dash_snapshot(client,url):
    # Inspect only a directly declared, unencrypted, dynamic MPD; never fetch
    # media segments, license servers, XLinks, or external resources.
    if not clean(url,url) or not allowed(url) or not urlsplit(url).path.lower().endswith('.mpd'):
        return 'unreviewed',None
    status,body=client.fetch(url)
    if status!=200:return str(status),None
    if '<!DOCTYPE' in body.upper() or '<!ENTITY' in body.upper():return 'unsafe-xml',None
    try:
        mpd=ET.fromstring(body)
        if mpd.tag.rsplit('}',1)[-1]!='MPD' or mpd.get('type')!='dynamic':return 'not-open-live',None
        tags=[node.tag.rsplit('}',1)[-1] for node in mpd.iter()]
        if 'ContentProtection' in tags:return 'encrypted',None
        published=datetime.fromisoformat(mpd.get('publishTime','').replace('Z','+00:00'))
        if published.tzinfo is None:return 'no-publish-time',None
        # Timeline/segment-number evidence, independent of an updated header.
        segments=[(node.tag.rsplit('}',1)[-1],sorted(node.attrib.items())) for node in mpd.iter()
                  if node.tag.rsplit('}',1)[-1] in ('S','SegmentTemplate','SegmentURL')]
        if not segments:return 'no-timeline',None
        return 'dynamic',(published,key(json.dumps(segments,sort_keys=True)))
    except (ET.ParseError,ValueError):return 'invalid-mpd',None

def probe_dash_pair(client,url,wait=12):
    status,a=dash_snapshot(client,url)
    if a is None:return 'first-'+status
    time.sleep(wait)
    status,b=dash_snapshot(client,url)
    if b is None:return 'second-'+status
    return 'advancing-dash-manifest' if b[0]>a[0] and b[1]!=a[1] else 'not-advancing'

def historical_attempts(folder):
    # Only sanitized prior reports downloaded by the repository workflow.
    # Count transport attempts by fingerprint, not directory/page visits.
    attempts=Counter()
    if folder is None:return attempts
    for path in sorted(folder.glob('*/report.json'))[-30:]:
        try:
            if path.stat().st_size>5_000_000:continue
            report=json.loads(path.read_text())
            if report.get('schema')!=4:continue
            for row in report.get('candidates',[]):
                fp=row.get('fingerprint','')
                if re.fullmatch(r'[a-f0-9]{64}',fp) and row.get('transport_status'):
                    attempts[fp]+=1
        except (OSError,ValueError,TypeError,AttributeError):continue
    return attempts


def probe_order(candidates,cycle,attempts):
    items=sorted(candidates)
    if not items:return []
    offset=(cycle*MAX_CANDIDATE_PROBES)%len(items)
    rotated=items[offset:]+items[:offset]
    return sorted(rotated,key=lambda fp:attempts.get(fp,0))[:MAX_CANDIDATE_PROBES]


def audit_transient(summary,urls,client,reviewed,video_check,manifest_check,cycle,verified=None,attempts=None):
    # Never keep or publish URLs, frames, signed player URLs or media keys.
    rows={r['fingerprint']:r for r in summary['candidates']}
    verified=set() if verified is None else verified
    for fp,row in rows.items():
        row['previously_verified_view']=fp in verified
    if video_check:
        for fp in sorted(reviewed & urls.keys()):
            r=rows[fp];kind=r.get('kind','hls')
            if kind not in ('hls','snapshot','mjpeg'):continue
            result,frame=sample(urls[fp]) if kind=='hls' else sample_image(urls[fp],kind,client)
            r['sample_status']=result['status']
            if frame is not None:
                r.update(width=result['width'],height=result['height'],playlist_timestamp=result.get('timestamp',False),playlist_time=result.get('playlist_time'),playlist_time_status=result.get('playlist_time_status','absent'))
            del frame
    if manifest_check:
        candidates=probe_order(set(urls)-reviewed-verified,cycle,attempts or {})
        if candidates:
            with ThreadPoolExecutor(max_workers=4) as pool:
                for fp,status in zip(candidates,pool.map(lambda fp:probe_dash_pair(client,urls[fp]) if rows[fp].get('kind')=='dash' else probe_manifest_pair(client,urls[fp]),candidates)):
                    rows[fp]['transport_status']=status
    summary['reviewed_sampled']=sum('sample_status' in r for r in rows.values())
    summary['manifest_probed']=sum('transport_status' in r for r in rows.values())
    summary['advancing_manifests']=sum(r.get('transport_status') in ('advancing-manifest','advancing-dash-manifest') for r in rows.values())
    summary['previously_unprobed_attempts']=sum('transport_status' in r and not (attempts or {}).get(fp) for fp,r in rows.items())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--catalog', type=int, help='One catalog index; overrides multi-root rotation')
    parser.add_argument('--roots', type=int, default=min(len(SOURCES),MAX_ROOTS), help='Catalog roots per hourly run')
    parser.add_argument('--workers', type=int, default=MAX_WORKERS, choices=range(1,MAX_WORKERS+1))
    parser.add_argument('--manifest-check',action='store_true',help='Bounded double public HLS playlist check; never count as verified live video')
    parser.add_argument('--pages', type=int, default=12, help='Page limit per catalog')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--video-check', action='store_true')
    parser.add_argument('--history-dir',type=Path,help='Prior sanitized discovery report directories; prioritize not-yet-probed fingerprints')
    args = parser.parse_args()
    if not 1 <= args.pages <= MAX_PAGES:
        parser.error(f'pages must be between 1 and {MAX_PAGES}')
    if not 1 <= args.roots <= MAX_ROOTS:
        parser.error(f'roots must be between 1 and {MAX_ROOTS}')
    now=datetime.now(timezone.utc)
    hour=int(now.timestamp() // 3600)
    reviewed=set(re.findall(r"fingerprint:'([a-f0-9]{64})'", PROFILE_FILE.read_text()))
    if args.catalog is not None:
        plan=[(args.catalog % len(SOURCES),0)]
    else:
        plan=schedule_roots(hour,min(args.roots,len(SOURCES)))
    client=PublicCatalog()
    reports,urls=scan_plan(plan,client,reviewed,args.pages,args.workers)
    summary=merge_batches(reports)
    # The durable registry prevents spending the new-stream verification budget
    # on addresses already independently confirmed in earlier audits.
    ledger=json.loads(LEDGER_FILE.read_text())
    verified={r['fingerprint'] for r in ledger['verified_live_streams']}
    attempts=historical_attempts(args.history_dir)
    # Preserve the manually audited attempts even after Actions artifacts expire.
    for row in ledger.get('latest_public_catalog_audit',{}).get('transport_probes',[]):
        fp=row.get('fingerprint','')
        if re.fullmatch(r'[a-f0-9]{64}',fp) and row.get('status'):
            attempts[fp]+=1
    audit_transient(summary,urls,client,reviewed,args.video_check,args.manifest_check,hour,verified,attempts)
    report={'schema':4,'checked_at':now.isoformat(),'roots_checked':len(reports),
            'unique_listing_pages_checked':len(client.listing_cache),'robots_status':client.robots_status,**summary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='candidates'}))

if __name__ == '__main__':
    main()
