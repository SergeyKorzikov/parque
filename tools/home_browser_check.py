"""Clean-root regression with a deterministic, synthetic POI *test fixture*.
No fixture is shipped with the app. Both map engines must show parking, not cameras.
"""
import argparse,base64,time
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--chromium')
parser.add_argument('--url',default='http://127.0.0.1:4173/parque/')
args=parser.parse_args()

def varint(n):
    b=bytearray()
    while n>=128:b.append((n&127)|128);n>>=7
    b.append(n)
    return bytes(b)
def intfield(tag,n):return varint(tag<<3)+varint(n)
def field(tag,b):return varint(tag<<3|2)+varint(len(b))+b
# Geographic parking POIs on a regular lattice in each visible test tile.
features=b''
for x in range(256,4096,512):
    for y in range(256,4096,512):
        features+=field(2,field(2,b'\x00\x00')+intfield(3,1)+field(4,varint(9)+varint(x*2)+varint(y*2)))
tile=field(3,field(1,b'poi')+features+field(3,b'subclass')+field(4,field(1,b'parking'))+intfield(5,4096)+intfield(15,2))
headers={'Access-Control-Allow-Origin':'*'}
tiles='https://tiles.openfreemap.org/test/{z}/{x}/{y}.pbf'
style={'version':8,'sources':{'openmaptiles':{'type':'vector','tiles':[tiles],'minzoom':14,'maxzoom':14}},'glyphs':'https://example.invalid/{fontstack}/{range}.pbf','layers':[{'id':'background','type':'background','paint':{'background-color':'#222'}}]}
png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')

def install(context,live=False):
    context.route('https://tiles.openfreemap.org/styles/dark',lambda r:r.fulfill(json=style,headers=headers))
    context.route('https://tiles.openfreemap.org/planet',lambda r:r.fulfill(json={'tiles':[tiles]},headers=headers))
    context.route('https://tiles.openfreemap.org/test/**',lambda r:r.fulfill(body=tile,content_type='application/x-protobuf',headers=headers))
    context.route('https://tile.openstreetmap.org/**',lambda r:r.fulfill(body=png,content_type='image/png'))
    context.route('https://example.invalid/**',lambda r:r.fulfill(status=200,body=b'',headers=headers))
    if live:
        context.route('**/observations.json',lambda r:r.fulfill(json={'metropolia':{'time':int(time.time()*1000),'states':['occupied']+['unknown']*19}}))

def check(page):
    try:page.locator('.result-row').first.wait_for(timeout=30000)
    except Exception:
        print('Parking map diagnostics:',page.locator('body').inner_text()[:1800],flush=True)
        print('Map bounds:',page.locator('.map-area').bounding_box(),flush=True)
        raise
    assert page.locator('.result-row').count()>0
    assert page.locator('[data-camera-profile],.public-view-marker,[data-fallback-profile],[data-fallback-view],.street-link').count()==0
    # Parking map UI must not link out to any source camera pages.
    assert page.locator('.map-area a:not(.maplibregl-ctrl-logo):not([href*="openstreetmap.org"]):not([href*="openfreemap.org"]):not([href*="maplibre.org"]):not([href*="leafletjs.com"])').count()==0
    assert page.get_by_text('No current readings',exact=True).is_visible()
    assert page.locator('[data-parking-observation]').count()==0

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,args=['--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    try:
        for viewport in ({'width':1280,'height':800},{'width':390,'height':844}):
            context=browser.new_context(viewport=viewport,service_workers='block')
            install(context)
            page=context.new_page()
            page.on('pageerror',lambda e:print('Page error:',e,flush=True))
            page.goto(args.url,wait_until='domcontentloaded')
            check(page)
            page.locator('.result-row').first.click()
            page.get_by_role('region',name='Selected parking details').wait_for()
            page.reload(wait_until='domcontentloaded');check(page)
            print(f'Clean root {viewport}: clickable mapped parking, no camera links or unmeasured markers.',flush=True)
            context.close()
        context=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
        install(context)
        context.add_init_script("""const original=HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext=function(kind,...args){if(String(kind).startsWith('webgl'))return null;return original.call(this,kind,...args)}""")
        page=context.new_page()
        page.goto(args.url,wait_until='domcontentloaded')
        page.locator('.fallback-parking-pin').first.wait_for(timeout=30000)
        check(page)
        print('No WebGL: geographic street map and clickable mapped parking, no camera links.',flush=True)
        context.close()
        context=browser.new_context(viewport={'width':1280,'height':800},service_workers='block')
        install(context,live=True)
        page=context.new_page()
        page.goto(args.url,wait_until='domcontentloaded')
        page.locator('[data-parking-observation="metropolia"]').wait_for(timeout=30000)
        assert page.get_by_text('1 observed occupied · 1 monitored area',exact=True).is_visible()
        print('Fresh aggregate automatically appears without entering a feed URL.',flush=True)
        context.close()
    finally:browser.close()
