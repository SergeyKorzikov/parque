"""Bounded discovery batches for GitHub Actions; publish only non-image summaries.

A catalogue listing is never counted as a verified camera. Only already
reviewed profile fingerprints can be video-sampled automatically on Actions.
New sources require independent location, distinctness and permission review.
"""
from collections import Counter, deque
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
]
SOURCES = list(dict.fromkeys([*PAGES, INDEX, *ROOTS, HOD, ZEL,
                            *DISTRICT_ROOTS.values(), *ADDITIONAL_ROOTS]))
SCOPES = {url: district for district, url in DISTRICT_ROOTS.items()}
PROFILE_FILE = Path(__file__).resolve().parents[1] / 'apps/web/src/views.ts'
USER_AGENT = 'parque-public-catalog-check/1.0'
MAX_BYTES = 5_000_000
MAX_PAGES = 40
MAX_ROOTS = 5


def key(s):
    return sha256(s.encode()).hexdigest()


def extract(url, html):
    """Use only links explicitly published in the selected public catalogue."""
    links, feeds = parse(url, html)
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
        if host in ('www.hodstroitelstva.ru', 'hodstroitelstva.ru') and re.fullmatch(r'https://(?:www\.)?hodstroitelstva\.ru/spb/(?:index\.php/)?construction-photos/\d+-[a-z0-9-]+', u):
            links.add(u.replace('https://hodstroitelstva.ru/', 'https://www.hodstroitelstva.ru/'))
    return links, feeds


class PublicCatalog:
    """Follow reviewed hosts and respect robots rules; no guessed endpoints."""
    def __init__(self):
        self.robots = {}
        self.last = {}

    def get(self, url, limit):
        domain = urlsplit(url).netloc
        elapsed = time.monotonic() - self.last.get(domain, 0)
        if elapsed < 1:
            time.sleep(1 - elapsed)
        self.last[domain] = time.monotonic()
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


def batch(root, browser, reviewed, limit=MAX_PAGES, video_check=False, cycle=0):
    queue = deque([root])
    visited = set()
    statuses = Counter()
    discovered = {}
    while queue and len(visited) < limit:
        page = queue.popleft()
        if page in visited:
            continue
        visited.add(page)
        status, html = browser.fetch(page)
        statuses[str(status)] += 1
        if status != 200:
            continue
        links, feeds = extract(page, html)
        pending = sorted(links - visited)
        # Rotate the first-layer queue so large catalogues cannot starve
        # the same tail of entries on every scheduled run.
        if page == root and pending:
            offset = cycle * max(1, limit - 1) % len(pending)
            pending = pending[offset:] + pending[:offset]
        queue.extend(pending)
        for feed in feeds:
            if not allowed(feed):
                continue
            fingerprint = key(feed)
            entry = {
                'fingerprint': fingerprint,
                'provider': urlsplit(feed).hostname,
                'catalog': root,
                'status': 'candidate',
            }
            discovered.setdefault(fingerprint, (entry, feed))
    result = []
    for fingerprint, (entry, feed) in sorted(discovered.items()):
        if fingerprint in reviewed:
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
                entries[fp]={**row, 'catalogs':[row['catalog']]}
            else:
                prev=entries[fp]
                if row['catalog'] not in prev['catalogs']:
                    prev['catalogs'].append(row['catalog'])
                if row.get('sample_status') or (row['status']=='reviewed-profile' and prev['status']!='reviewed-profile'):
                    catalogs=prev['catalogs']
                    prev.update(row, catalogs=catalogs)
    return {
        'catalog_batches': [{k:v for k,v in item.items() if k!='candidates'} for item in batches],
        'pages_checked': sum(item['pages_checked'] for item in batches),
        'candidate_addresses': len(entries),
        'reviewed_sampled': sum('sample_status' in entry for entry in entries.values()),
        'candidates': sorted(entries.values(), key=lambda e:e['fingerprint']),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--catalog', type=int, help='One catalog index; overrides multi-root rotation')
    parser.add_argument('--roots', type=int, default=4, help='Catalog roots per hourly run')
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
        plan=schedule_roots(hour,args.roots)
    client=PublicCatalog()
    reports=[]
    sampled=set()
    for index,cycle in plan:
        root=SOURCES[index]
        report=batch(root,client,reviewed-sampled,args.pages,args.video_check,cycle)
        report['search_scope']=SCOPES.get(root,'Moscow / location review required')
        report['cycle']=cycle
        for row in report['candidates']:
            if row['fingerprint'] in reviewed:
                row['status']='reviewed-profile'
            if 'sample_status' in row:
                sampled.add(row['fingerprint'])
        reports.append(report)
    summary=merge_batches(reports)
    report={'schema':2,'checked_at':now.isoformat(),'roots_checked':len(reports),**summary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='candidates'}))

if __name__ == '__main__':
    main()
