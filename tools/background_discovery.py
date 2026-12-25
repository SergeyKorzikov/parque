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
SOURCES = [*PAGES, INDEX, *ROOTS, HOD, ZEL]
PROFILE_FILE = Path(__file__).resolve().parents[1] / 'apps/web/src/views.ts'
USER_AGENT = 'parque-public-catalog-check/1.0'
MAX_BYTES = 5_000_000
MAX_PAGES = 40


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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--catalog', type=int)
    parser.add_argument('--pages', type=int, default=MAX_PAGES)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--video-check', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.pages <= MAX_PAGES:
        parser.error(f'pages must be between 1 and {MAX_PAGES}')
    now = datetime.now(timezone.utc)
    # Hourly rotation; no need for an always-running server.
    hour = int(now.timestamp() // 3600)
    idx = (hour if args.catalog is None else args.catalog) % len(SOURCES)
    cycle = hour // len(SOURCES) if args.catalog is None else 0
    reviewed = set(re.findall(r"fingerprint:'([a-f0-9]{64})'", PROFILE_FILE.read_text()))
    report = {
        'schema': 1,
        'checked_at': now.isoformat(),
        "cycle": cycle,
        **batch(SOURCES[idx], PublicCatalog(), reviewed, args.pages, args.video_check, cycle),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'candidates'}))


if __name__ == '__main__':
    main()
