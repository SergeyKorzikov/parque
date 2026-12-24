"""Local result server. Run after building apps/web, with a private JSON list of URLs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread,Lock
import argparse,json,time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]/'apps/web/dist'
HOST='127.0.0.1'
rows={}
lock=Lock()

def report(key,reading):
    with lock:
        rows[key]=reading

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.headers.get('Host')!=f'{HOST}:{self.server.server_port}':
            return self.send_error(403)
        if self.path!='/observations.json':
            return super().do_GET()
        now=time.time()*1000
        with lock:
            data=json.dumps({key:r if r and -3000<=now-r['time']<90000 else None
                             for key,r in rows.items()}).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self,*args):pass

def run(feeds,port,**launch):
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
            while True:page.wait_for_timeout(1000)
        finally:
            browser.close()
            server.shutdown()

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('config',type=Path)
    cli.add_argument('--port',type=int,default=8791)
    args=cli.parse_args()
    if args.config.resolve().is_relative_to(ROOT):raise ValueError('Keep config outside web root')
    run(json.loads(args.config.read_text()),args.port)
