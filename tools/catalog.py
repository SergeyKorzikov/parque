"""Sample published outdoor HLS links from curated catalogs. Never probe devices."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin,urlsplit
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone, timedelta
import argparse,json,re,subprocess,time
import requests
from bs4 import BeautifulSoup
import cv2 as cv
import numpy as np

PAGES=['https://camrealtime.ru/'+p+'/' for p in ('moskva','kamery-goroda-moskva-onlajn','interesnye-kamery-goroda-moskva-onlajn','zhilye-kompleksy-moskvy-kamery-onlajn')]
INDEX='https://youwebcams.org/location/moskva/'
HOSTS=set('camrealtime.ru youwebcams.org rtsp2.videocam.online hls-pik.cdnvideo.ru cam.skistat.ru cameras.inetcom.ru stream3.exdesign.ru cam.indikom.ru 20.rxmx.ru 18.rxmx.ru 28.rxmx.ru 15.rxmx.ru www.intek-m.ru hls-spb03.timetechnology.ru'.split())
def allowed(url):
    u=urlsplit(url)
    return u.scheme=='https' and u.hostname in HOSTS and not u.username and not u.password and (u.port in (None,443) or (u.hostname=='hls-spb03.timetechnology.ru' and u.port==8080))

def read(url,limit=2000000):
    if not allowed(url):raise ValueError('unreviewed provider')
    with requests.get(url,timeout=(6,15),stream=True,allow_redirects=False) as r:
        r.raise_for_status()
        if r.is_redirect:raise ValueError('redirect')
        data=bytearray()
        for block in r.iter_content(65536):
            data.extend(block)
            if len(data)>limit:raise ValueError('size limit')
        return bytes(data),r.headers.get('Access-Control-Allow-Origin')=='*'

def page(url):
    try:
        data=read(url)[0].decode('utf8','replace').replace('\\/','/')
        return list(dict.fromkeys(re.findall(r"""https://[^"'<>\s]+?\.m3u8(?=["'\s<])""",data)))
    except Exception:return None

def discover():
    urls=PAGES.copy()
    try:
        s=BeautifulSoup(read(INDEX)[0],'html.parser')
        urls+=list(dict.fromkeys(t['href'] for t in s.select('a[href]')
                     if re.fullmatch('https://youwebcams.org/moskva/'+r'[^/]+/',t['href']) and 'page' not in t['href']))[:100]
    except Exception:pass
    found={}
    failures=0
    with ThreadPoolExecutor(3) as pool:
        for url,feeds in zip(urls,pool.map(page,urls)):
            if feeds is None:failures+=1
            for link in feeds or []:found.setdefault(link,url)
    print(json.dumps(dict(pages=len(urls),failed=failures,links=len(found))),flush=True)
    return found

def media_segments(body):
    """Return exact media segment URLs and playlist timeline times.
    A valid program date is playlist evidence, not proof of the scene clock.
    Never extrapolate across a discontinuity or an invalid duration.
    """
    segments=[]
    stamp=None
    duration=None
    for raw in body.splitlines():
        line=raw.strip()
        if line.startswith('#EXT-X-PROGRAM-DATE-TIME:'):
            try:
                stamp=datetime.fromisoformat(line.split(':',1)[1].replace('Z','+00:00'))
                if stamp.tzinfo is None:stamp=None
            except ValueError:stamp=None
        elif line=='#EXT-X-DISCONTINUITY':
            stamp=None
            duration=None
        elif line.startswith('#EXTINF:'):
            try:
                seconds=float(line.split(':',1)[1].split(',',1)[0])
                duration=seconds if 0<seconds<=60 else None
            except ValueError:duration=None
        elif line and not line.startswith('#'):
            segments.append((line,stamp))
            stamp=stamp+timedelta(seconds=duration) if stamp is not None and duration is not None else None
            duration=None
    return segments

def timeline_status(stamp,now):
    if stamp is None:return 'absent'
    seconds=(now-stamp).total_seconds()
    if seconds< -3:return 'future'
    return 'recent' if seconds<90 else 'stale'

def sample(url):
    result=dict(key=sha256(url.encode()).hexdigest(),status='provider-review',cors=True)
    if not allowed(url):return result,None
    try:
        for _ in range(3):
            raw,cors=read(url)
            result['cors'] &= cors
            body=raw.decode('utf8')
            if not body.strip().startswith('#EXTM3U') or '#EXT-X-KEY' in body or '#EXT-X-ENDLIST' in body:
                result['status']='not-open-live';break
            paths=[v.strip() for v in body.splitlines() if v and not v.startswith('#')]
            if '#EXTINF' not in body:
                url=urljoin(url,paths[0]);continue
            result['timestamp']='#EXT-X-PROGRAM-DATE-TIME' in body
            segments=media_segments(body)
            selected,stamp=segments[-2 if len(segments)>1 else -1]
            result['playlist_time']=stamp.astimezone(timezone.utc).isoformat() if stamp is not None else None
            result['playlist_time_status']=timeline_status(stamp,datetime.now(timezone.utc))
            segment,cors=read(urljoin(url,selected),10000000)
            result['cors'] &= cors
            out=subprocess.run(['ffmpeg','-v','quiet','-threads','1','-protocol_whitelist','pipe','-f','mpegts','-i','pipe:0','-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'],input=segment,stdout=subprocess.PIPE,timeout=15).stdout
            if not out:break
            image=cv.imdecode(np.frombuffer(out,np.uint8),cv.IMREAD_COLOR)
            result.update(status='decoded',width=image.shape[1],height=image.shape[0],sampled=int(time.time()))
            return result,image
        else:result['status']='nested'
        if result['status']=='provider-review':result['status']='decode-failed'
    except requests.HTTPError as e:result['status']='http-'+str(e.response.status_code)
    except Exception as e:result['status']=type(e).__name__
    return result,None

def audit(found,folder):
    folder.mkdir(exist_ok=True,parents=True)
    def check(url):
        record,frame=sample(url)
        record['page']=found[url]
        if frame is not None:
            cv.imwrite(str(folder/(record['key']+'.jpg')),frame,[cv.IMWRITE_JPEG_QUALITY,92])
        print(record['key'][:8],record['status'],flush=True)
        return record
    with ThreadPoolExecutor(5) as pool:
        records=list(pool.map(check,found))
    (folder/'results.json').write_text(json.dumps(records,indent=2))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('scratch',type=Path,help='private temporary directory outside the web root')
    cli.add_argument('--save-urls',action='store_true',help='Save a private local list for review before use with collector.py')
    args=cli.parse_args()
    found=discover()
    audit(found,args.scratch)
    if args.save_urls:
        with (args.scratch/'feeds.json').open('x') as output:
            json.dump(list(found),output)

def decode_still(data):
    """Decode bounded image bytes without treating receipt time as capture time."""
    if not data or len(data)>5_000_000:return None
    image=cv.imdecode(np.frombuffer(data,np.uint8),cv.IMREAD_COLOR)
    if image is None or image.size>30_000_000:return None
    return image


def first_jpeg(data):
    """Extract a completed first JPEG from a bounded multipart byte prefix."""
    start=data.find(b'\xff\xd8')
    if start<0:return None
    end=data.find(b'\xff\xd9',start+2)
    return data[start:end+2] if end>=0 else None


def sample_image(url,kind,client):
    """One image from a previously reviewed, expressly permitted media URL.

    Caller must first authorize the physical view and source use; robots
    and host restrictions are checked here too. No recording or inference of
    capture time; snapshots and multipart streams need independent time proof.
    """
    from public_players import clean
    result={'key':sha256(url.encode()).hexdigest(),'kind':kind,'status':'provider-review',
            'playlist_time':None,'playlist_time_status':'absent'}
    if kind not in ('snapshot','mjpeg') or not clean(url,url) or not allowed(url) or not client.permitted(url):
        return result,None
    try:
        with requests.get(url,headers={'User-Agent':'parque-public-catalog-check/1.0'},
                          timeout=(5,10),stream=True,allow_redirects=False) as response:
            if response.status_code!=200:
                result['status']='http-'+str(response.status_code);return result,None
            mime=response.headers.get('Content-Type','').lower()
            if kind=='mjpeg' and not mime.startswith('multipart/x-mixed-replace') or kind=='snapshot' and not mime.startswith('image/'):
                result['status']='unexpected-media-type';return result,None
            data=bytearray()
            started=time.monotonic()
            image=None
            for block in response.iter_content(8192):
                data.extend(block)
                if len(data)>5_000_000 or time.monotonic()-started>10:break
                if kind=='mjpeg' and (jpeg:=first_jpeg(data)):
                    image=decode_still(jpeg);break
            else:
                if kind=='snapshot':image=decode_still(data)
            if image is not None:
                result.update(status='decoded',width=image.shape[1],height=image.shape[0])
                return result,image
            result['status']='decode-failed'
    except requests.RequestException as e:result['status']=type(e).__name__
    return result,None
