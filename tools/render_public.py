"""Bounded second-pass public DOM adapter for JS-rendered camera listings.

The browser is anonymous, media/image downloads are blocked, third-party player
frames aren't loaded, and only same-origin GETs / explicitly published scripts
are permitted after independent robots checks. No network-response harvesting,
private APIs, playback extraction, cookie reuse, login, or bypass.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from collections import Counter
from bs4 import BeautifulSoup
from background_discovery import PublicCatalog, extract_all, safe_listing, key
from public_players import clean
import json,argparse
from playwright.sync_api import sync_playwright,TimeoutError as PlaywrightTimeout

ROOTS=[
 'https://gidcam.ru/city/moscow',
 'https://slava-moscow.com/progress?type=broadcast',
 'https://business.level.ru/projects/zvenigorodskaya/',
 'https://level.ru/projects/paveletskaya-city/',
 'https://level.ru/projects/michurinskij-komfort/',
 'https://mih.rg-dev.ru/novaya-glavnaya',
 'https://www.mr-group.ru/projects/cityzen/',
 'https://riverpark-kutuzovskiy.ru/info/onlinecam/',
 'https://sbercity.ru/progress?camera=true',
 'https://overlookcams.com/cam/moscow/',
 'https://www.spotcameras.com/en/cams/Europe/Russia/5222-Moscow-iVideon-Russia',
 'https://podmoscowe.ru/veb-kamery-moskvy-na-karte/',
]

def route_allowed(root,url,method,kind,main_navigation,scripts):
    if method!='GET' or not clean(url,url,query=True):return False
    if kind not in ('document','script','xhr','fetch'):return False
    if kind=='document' and not main_navigation:return False
    p=urlsplit(url)
    path=p.path.lower()
    if path.endswith(('.m3u8','.mpd','.mjpg','.mjpeg','.jpg','.jpeg','.png','.webp','.ts','.m4s','.mp4','.webm','.aac','.key','.zip')):return False
    if any(word in path.split('/') for word in ('login','logout','auth','admin','account','register','profile','payment','license','token')):return False
    return PublicCatalog.same_canonical_host(root,url) or kind=='script' and url in scripts

def render(browser,client,root,html,timeout_ms=15000):
    scripts={u for tag in BeautifulSoup(html,'html.parser').select('script[src]')
             if (u:=clean(root,urljoin(root,tag['src']),query=True))}
    requests=Counter()
    context=browser.new_context(user_agent='parque-public-catalog-check/1.0',
        service_workers='block',accept_downloads=False,java_script_enabled=True)
    page=context.new_page()
    def route_handler(route):
        req=route.request
        try:
            top=req.is_navigation_request() and req.frame==page.main_frame
            if not route_allowed(root,req.url,req.method,req.resource_type,top,scripts):
                requests['blocked']+=1;route.abort();return
            # A hard limit prevents a single page from creating a large crawler.
            if requests['allowed']>=60 or not client.permitted(req.url):
                requests['blocked']+=1;route.abort();return
            requests['allowed']+=1;route.continue_()
        except Exception:
            route.abort()
    context.route('**/*',route_handler)
    context.route_web_socket('**/*',lambda ws:ws.close())
    try:
        try:page.goto(root,wait_until='domcontentloaded',timeout=timeout_ms)
        except PlaywrightTimeout:pass
        page.wait_for_timeout(2200)
        # Only the ordinary rendered public DOM. The query excludes invisible
        # analytics objects, blobs, and network response bodies.
        html2=page.evaluate("""() => Array.from(document.querySelectorAll('a[href], iframe, video, source, embed, object, img[data-snapshot-url], [data-player], [data-iframe], [data-video], [data-hls], [data-stream], [data-url]')).slice(0,3500).map(e=>e.outerHTML.slice(0,3000)).join('\\n')""")
        links,media=extract_all(root,html2)
        return {'root':root,'status':'rendered','requests':dict(requests),'link_count':len(links),
                'candidates':[{'fingerprint':key(u),'provider':urlsplit(u).hostname,
                          'kind':ref.kind,'adapter':ref.adapter,'public_listing':safe_listing(root,root)}
                         for u,ref in sorted(media.items())]}
    except Exception:
        return {'root':root,'status':'render-error','requests':dict(requests),'candidates':[]}
    finally:context.close()

def fixture_check(browser):
    # An actual browser fixture: lazy player inserted by JavaScript after load,
    # with all network access blocked. This proves the DOM pass, not camera liveness.
    context=browser.new_context(service_workers='block')
    context.route('**/*',lambda route:route.abort())
    try:
        page=context.new_page()
        page.set_content("""<div id="mount"></div><script>document.getElementById("mount").innerHTML='<iframe data-src="https://rtsp.me/embed/fixture"></iframe>'</script>""")
        html=page.locator('#mount').inner_html()
        _,media=extract_all('https://example.org/',html)
        if not any(ref.adapter=='rtsp-me' for ref in media.values()):raise RuntimeError('Rendered player fixture failed')
    finally:context.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--limit',type=int,default=8,choices=range(1,len(ROOTS)+1))
    p.add_argument('--chromium')
    args=p.parse_args()
    client=PublicCatalog()
    # Only previously reviewed publication pages, rotating a bounded batch.
    cycle=int(datetime.now(timezone.utc).timestamp()//3600)
    roots=[ROOTS[(cycle+i)%len(ROOTS)] for i in range(args.limit)]
    with ThreadPoolExecutor(4) as pool: pages=list(pool.map(client.fetch,roots))
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium,headless=True,args=['--disable-dev-shm-usage'])
        try:
            fixture_check(browser)
            for root,(status,body) in zip(roots,pages):
                if status!=200:
                    row={'root':root,'status':str(status),'candidates':[]}
                else:
                    _,static=extract_all(root,body)
                    row=render(browser,client,root,body)
                    row['new_rendered_candidates']=sum(r['fingerprint'] not in {key(u) for u in static} for r in row['candidates'])
                rows.append(row)
                print(json.dumps({k:v for k,v in row.items() if k!='candidates'}|{'candidates':len(row['candidates'])}),flush=True)
        finally:browser.close()
    candidates={r['fingerprint']:r for row in rows for r in row['candidates']}
    result={'schema':1,'checked_at':datetime.now(timezone.utc).isoformat(),'roots_checked':len(rows),
            'statuses':dict(Counter(r['status'] for r in rows)),
            'candidate_kinds':dict(Counter(r['kind'] for r in candidates.values())),
            'results':rows,'robots_status':client.robots_status}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
