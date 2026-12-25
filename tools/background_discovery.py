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
import html as html_utils
import json
import re
import time
import requests
from bs4 import BeautifulSoup
from catalog import PAGES, INDEX, allowed, sample
from moscow_catalog import ROOTS, parse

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
MAX_CANDIDATE_PROBES = 24
WORLD_PATH = '/cams/moscow-webcam-online/'
PLAYER_HOSTS = {'videocam.online', 'open.ivideon.com', 'video.enforta.ru', 'rtsp.me', 'monitoring.timetechnology.ru', 'cameras.inetcom.ru', 'rtsp.ru'}
HOD_HOSTS = {'www.hodstroitelstva.ru', 'hodstroitelstva.ru'}


def canonical(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ''))


def key(s):
    return sha256(s.encode()).hexdigest()


def public_hls(url):
    """Explicitly advertised plain HTTPS HLS URL, no auth, tokens, VOD or guessed devices."""
    try:
        u=urlsplit(url)
        return (u.scheme=='https' and u.hostname and not u.username and not u.password
                and not u.query and not u.fragment and u.path.endswith('.m3u8')
                and not any(part in u.path.lower() for part in ('/archives/','/vod/','.mp4/')))
    except ValueError:
        return False


def extract(url, html):
    """Use only links explicitly published in the selected public catalogue."""
    links, feeds = parse(url, html)
    # Record previously unknown provider addresses as hashed candidates only.
    # Only catalog.allowed() providers can be transport-probed or video-sampled.
    decoded=html_utils.unescape(html.replace('\\/','/'))
    for match in re.findall(r"""https://[^\s'"<>]+?\.m3u8(?=[&'"\s<]|$)""",decoded):
        target='https://'+match.split('https://')[-1]
        if public_hls(target):feeds.add(target)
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
    for a in soup.select('iframe[src]'):
        u=canonical(urljoin(url,a['src'])); target=urlsplit(u)
        if target.scheme=='https' and target.hostname in PLAYER_HOSTS and not target.username and not target.password and (target.port is None or target.port==443):
            links.add(u)
        # Some public listings put the HLS inside an explicitly advertised iframe URL.
        if target.hostname=='www.geocam.ru' and target.path=='/js/player/playerjs.html':
            for feed in parse_qs(target.query).get('file',[]):
                if allowed(feed) and not urlsplit(feed).query:
                    feeds.add(feed)
    # Preserve only canonical links without credential-like query keys. Player URLs
    # remain transient; no raw embedded-player identifiers are written to reports.
    links={u for u in links if not any(k.lower() in ('token','key','password','auth','signature','sig','session') for k in parse_qs(urlsplit(u).query))}
    return links, feeds


class PublicCatalog:
    """Follow reviewed hosts and respect robots rules; no guessed endpoints."""
    def __init__(self):
        self.robots = {}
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
                links,feeds=extract(identity,body) if status==200 else (set(),set())
                self.listing_cache[identity]=(status,links,feeds)
            return self.listing_cache[identity]

    def get(self, url, limit):
        domain = urlsplit(url).netloc
        with self.guard:
            lane=self.locks[domain]
        # One request per host at once, even when multiple roots share a provider.
        with lane:
            elapsed = time.monotonic() - self.last.get(domain, 0)
            if elapsed < 1.5:
                time.sleep(1.5 - elapsed)
            self.last[domain] = time.monotonic()
            return self._get(url, limit)

    def _get(self, url, limit):
        try:
            with requests.get(url, headers={'User-Agent': USER_AGENT},
                              timeout=(5, 12), stream=True, allow_redirects=False) as response:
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

    def fetch(self, url):
        u = urlsplit(url)
        if u.scheme != 'https' or u.username or u.password:
            return 'unreviewed', ''
        with self.guard:
            robot_lane=self.robots_locks[u.netloc]
        with robot_lane:
            if u.netloc not in self.robots:
                origin = f'https://{u.netloc}/robots.txt'
                status, body = self.get(origin, 500_000)
                rp = RobotFileParser()
                if status == 200:
                    rp.parse(body.splitlines())
                elif status == 404:
                    rp.parse(['User-agent: *', 'Disallow:'])
                else:
                    rp.parse(['User-agent: *', 'Disallow: /'])
                self.robots[u.netloc] = rp
        if not self.robots[u.netloc].can_fetch(USER_AGENT, url):
            return 'robots-or-unavailable', ''
        return self.get(url, MAX_BYTES)


def safe_listing(page,root):
    """Keep the public listing, not a player ID, stream URL, or any query token."""
    p=urlsplit(page)
    if p.hostname in PLAYER_HOSTS or p.path.endswith('.m3u8'):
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
            links,feeds=extract(page,html) if status==200 else (set(),set())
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
        for feed in feeds:
            if not public_hls(feed):
                continue
            fingerprint = key(feed)
            entry = {
                'fingerprint': fingerprint,
                'provider': urlsplit(feed).hostname,
                'catalog': root,
                'public_listing': safe_listing(page,root),
                'status': 'candidate' if allowed(feed) else 'provider-review',
            }
            discovered.setdefault(fingerprint, (entry, feed))
            if transient is not None and allowed(feed):
                transient.setdefault(fingerprint, feed)
    result = []
    for fingerprint, (entry, feed) in sorted(discovered.items()):
        if fingerprint in reviewed and allowed(feed):
            entry['status'] = 'reviewed-profile'
            if video_check:
                check, frame = sample(feed)
                entry['sample_status'] = check['status']
                if frame is not None:
                    entry['width'] = check['width']
                    entry['height'] = check['height']
                    entry['playlist_timestamp'] = check['timestamp']
                    entry['playlist_time'] = check.get('playlist_time')
                    entry['playlist_time_status'] = check.get('playlist_time_status', 'absent')
                del frame
        result.append(entry)
    return {
        'catalog': root, 'pages_checked': len(visited),
        'page_statuses': dict(statuses), 'queue_remaining': len(set(queue) - visited),
        'candidate_addresses': len(result), 'candidates': result,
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
        'candidate_addresses': len(entries),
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
            print(json.dumps({'root_index':index,'pages_checked':report['pages_checked'],'candidate_addresses':report['candidate_addresses'],'page_statuses':report['page_statuses']}),flush=True)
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


def audit_transient(summary,urls,client,reviewed,video_check,manifest_check,cycle,verified=None):
    # Never keep or publish URLs, frames, signed player URLs or media keys.
    rows={r['fingerprint']:r for r in summary['candidates']}
    verified=set() if verified is None else verified
    for fp,row in rows.items():
        row['previously_verified_view']=fp in verified
    if video_check:
        for fp in sorted(reviewed & urls.keys()):
            result,frame=sample(urls[fp]);r=rows[fp]
            r['sample_status']=result['status']
            if frame is not None:
                r.update(width=result['width'],height=result['height'],playlist_timestamp=result['timestamp'],playlist_time=result.get('playlist_time'),playlist_time_status=result.get('playlist_time_status','absent'))
            del frame
    if manifest_check:
        candidates=sorted(set(urls)-reviewed-verified)
        if candidates:
            offset=(cycle*MAX_CANDIDATE_PROBES)%len(candidates)
            candidates=(candidates[offset:]+candidates[:offset])[:MAX_CANDIDATE_PROBES]
            with ThreadPoolExecutor(max_workers=4) as pool:
                for fp,status in zip(candidates,pool.map(lambda fp:probe_manifest_pair(client,urls[fp]),candidates)):
                    rows[fp]['transport_status']=status
    summary['reviewed_sampled']=sum('sample_status' in r for r in rows.values())
    summary['manifest_probed']=sum('transport_status' in r for r in rows.values())
    summary['advancing_manifests']=sum(r.get('transport_status')=='advancing-manifest' for r in rows.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--catalog', type=int, help='One catalog index; overrides multi-root rotation')
    parser.add_argument('--roots', type=int, default=min(len(SOURCES),MAX_ROOTS), help='Catalog roots per hourly run')
    parser.add_argument('--workers', type=int, default=MAX_WORKERS, choices=range(1,MAX_WORKERS+1))
    parser.add_argument('--manifest-check',action='store_true',help='Bounded double public HLS playlist check; never count as verified live video')
    parser.add_argument('--pages', type=int, default=12, help='Page limit per catalog')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--video-check', action='store_true')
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
    audit_transient(summary,urls,client,reviewed,args.video_check,args.manifest_check,hour,verified)
    report={'schema':3,'checked_at':now.isoformat(),'roots_checked':len(reports),
            'unique_listing_pages_checked':len(client.listing_cache),**summary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='candidates'}))

if __name__ == '__main__':
    main()
