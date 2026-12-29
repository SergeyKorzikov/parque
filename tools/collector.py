"""Local result server. Run after building apps/web, with a private JSON list of URLs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread,Lock
import argparse,json,time,os,math
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]/'apps/web/dist'
HOST='127.0.0.1'
rows={}
lock=Lock()

# These are reviewed image positions, not verified legal parking bays.
PROFILE_COUNTS={'metropolia':20,'salaryevo':8,'green':4,'bay':6}

def sanitize(key,reading,now):
    if key not in PROFILE_COUNTS or not isinstance(reading,dict):return None
    stamp=reading.get('time')
    states=reading.get('states')
    if type(stamp) not in (int,float) or not math.isfinite(stamp) or not -3000<=now-stamp<90000:return None
    if not isinstance(states,list) or len(states)!=PROFILE_COUNTS[key] or any(s not in ('occupied','unknown') for s in states):return None
    if not any(s=='occupied' for s in states):return None
    return {'time':stamp,'states':states}

def report(key,reading):
    if key not in PROFILE_COUNTS:return
    with lock:
        rows[key]=sanitize(key,reading,time.time()*1000)

def snapshot():
    now=time.time()*1000
    with lock:
        return {key:checked for key,r in rows.items() if (checked:=sanitize(key,r,now)) is not None}

def write_snapshot(path):
    # Atomic replacement; no source URLs, video frames, secrets or device identifiers.
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(snapshot(),separators=(',',':')))
    os.replace(tmp,path)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.headers.get('Host')!=f'{HOST}:{self.server.server_port}':
            return self.send_error(403)
        if self.path!='/observations.json':
            return super().do_GET()
        data=json.dumps(snapshot()).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self,*args):pass

def run(feeds,port,snapshot_file=None,**launch):
    if not (ROOT/'index.html').is_file():raise RuntimeError('Build apps/web first')
    if not isinstance(feeds,list) or not feeds or not all(isinstance(u,str) for u in feeds):
        raise ValueError('Expected JSON array of camera URLs')
    with ThreadingHTTPServer((HOST,port),Handler) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://{HOST}:{server.server_port}/'
        browser=pw.chromium.launch(**launch)
        page=browser.new_page()
        page.expose_function('report',report)
        page.add_init_script('window.feeds='+json.dumps(feeds))
        page.goto(url+'?processor')
        page.wait_for_timeout(2500)
        if not rows:raise ValueError('No recognized profiles')
        print(url+'#local',flush=True)
        try:
            while True:
                page.wait_for_timeout(1000)
                if snapshot_file:write_snapshot(snapshot_file)
        finally:
            if snapshot_file:
                with lock:rows.clear()
                write_snapshot(snapshot_file)
            browser.close()
            server.shutdown()

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('config',type=Path)
    cli.add_argument('--port',type=int,default=8791)
    cli.add_argument('--snapshot-file',type=Path,help='Optional sanitized aggregate output, on an authorized host')
    args=cli.parse_args()
    if args.config.resolve().is_relative_to(ROOT):raise ValueError('Keep config outside web root')
    if args.snapshot_file and args.snapshot_file.resolve()==args.config.resolve():raise ValueError('Snapshot cannot overwrite private config')
    run(json.loads(args.config.read_text()),args.port,snapshot_file=args.snapshot_file)
