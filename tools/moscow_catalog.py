"""Expand public catalog links. Output stays private until location and rights review."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import argparse,json,re
import requests
from bs4 import BeautifulSoup
from catalog import allowed,audit

OKO='https://www.webcam-oko.ru/veb-kamery-moskvy-onlayn-v-realnom-vr/'
WORLD='https://www.world-cam.ru/cams/moscow-webcam-online/'
CITY='https://novostroycity.ru/sitemap.xml'
VITS='https://vits.tv/ru/cam-city/moscow/'
ROOTS=[OKO,WORLD,CITY,VITS]
PLAYERS={'videocam.online','monitoring.timetechnology.ru'}
DOMAINS={urlsplit(u).hostname for u in ROOTS}|PLAYERS

def parse(url,html):
    html=html.replace('\\/','/')
    if url==CITY:
        return set(re.findall(r'https://novostroycity.ru/novostroiki/webcams/[a-z0-9_-]+',html)),set()
    links=set()
    for tag in BeautifulSoup(html,'html.parser').select('a[href],iframe[src]'):
        target=urljoin(url,tag.get('href') or tag.get('src') or '').split('#')[0]
        parts=urlsplit(target)
        if parts.scheme!='https' or parts.netloc not in DOMAINS:continue
        if tag.name=='iframe' and parts.netloc in PLAYERS:
            links.add(target)
        elif target.startswith((OKO+'?vpage=',WORLD,'https://www.webcam-oko.ru/moskva-')):
            links.add(target)
        elif target.startswith('https://vits.tv/ru/cam/') and 'moscow' in parts.path:
            links.add(target)
    feeds=set()
    for candidate in re.findall(r"""https://[^\s"'<>]+?\.m3u8(?=["'\s<])""",html):
        v='https://'+candidate.split('https://')[-1]
        if '?' in v or '.mp4/' in v:continue
        try:
            if allowed(v):feeds.add(v)
        except ValueError:continue
    return links,feeds

def fetch(url):
    try:
        with requests.get(url,stream=True,timeout=(6,15),allow_redirects=False) as r:
            if r.status_code!=200:return None
            data=bytearray()
            for b in r.iter_content(65536):
                data.extend(b)
                if len(data)>5000000:return None
            return parse(url,data.decode('utf8','replace'))
    except (requests.RequestException,ValueError):return None

def expand():
    pending=set(ROOTS)
    seen=set()
    found={}
    failed=0
    with ThreadPoolExecutor(3) as pool:
        for _ in range(4):
            batch=sorted(pending-seen)[:max(0,600-len(seen))]
            if not batch:break
            seen.update(batch)
            for url,result in zip(batch,pool.map(fetch,batch)):
                if result is None:
                    failed+=1
                    continue
                links,feeds=result
                pending.update(links)
                for feed in feeds:found.setdefault(feed,url)
    print(dict(pages=len(seen),failed=failed,addresses=len(found)),flush=True)
    return found

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('scratch',type=Path)
    cli.add_argument('--sample',action='store_true',help='Sample a reviewed candidates.json in the scratch folder')
    args=cli.parse_args()
    target=args.scratch/'candidates.json'
    if args.sample:
        audit(json.loads(target.read_text()),args.scratch)
    else:
        args.scratch.mkdir(parents=True,exist_ok=True)
        with target.open('x') as out:json.dump(expand(),out,indent=2)
