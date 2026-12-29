"""Regression: clean root, no camera fragment or feed; deterministic neutral map style."""
import argparse
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--chromium')
parser.add_argument('--url',default='http://127.0.0.1:4173/parque/')
args=parser.parse_args()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,args=['--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    try:
        for viewport in ({'width':1280,'height':800},{'width':390,'height':844}):
            context=browser.new_context(viewport=viewport,service_workers='block')
            # The map backend is not under test: deterministic background with no
            # synthetic parking/availability, real MapLibre markers and fitting.
            context.route('https://tiles.openfreemap.org/styles/dark',lambda r:r.fulfill(json={'version':8,'sources':{},'glyphs':'https://example.invalid/{fontstack}/{range}.pbf','layers':[{'id':'background','type':'background','paint':{'background-color':'#222'}}]},headers={'Access-Control-Allow-Origin':'*'}))
            page=context.new_page()
            page.on('pageerror',lambda error:print('Page error:',str(error),flush=True))
            page.on('console',lambda message:print('Console:',message.text[:250],flush=True) if message.type=='error' else None)
            page.goto(args.url,wait_until='domcontentloaded')
            page.get_by_text('4 parking camera areas',exact=True).wait_for()
            page.get_by_text('0 connected',exact=False).wait_for()
            try:
                page.wait_for_function("""() => {
              const map=document.querySelector('.map-canvas'), nodes=[...document.querySelectorAll('[data-camera-profile]')];
              if(!map||nodes.length!==4)return false;
              const r=map.getBoundingClientRect();
              return nodes.every(n=>{const b=n.getBoundingClientRect();return b.width>0&&b.height>0&&b.x>=r.x&&b.y>=r.y&&b.right<=r.right&&b.bottom<=r.bottom;});
            }""",timeout=25000)
            except Exception:
                print(page.locator('.map-canvas').evaluate("""map=>({bounds:map.getBoundingClientRect().toJSON(),markers:[...map.querySelectorAll('[data-camera-profile]')].map(n=>({profile:n.dataset.cameraProfile,bounds:n.getBoundingClientRect().toJSON()}))})"""),flush=True)
                raise
            assert page.locator('[data-camera-profile]').count()==4
            assert page.locator('.public-view-marker').count()==8
            assert page.get_by_text('Metropolia · second view ↗',exact=False).count()==1
            assert page.get_by_text('JOIS · second view ↗',exact=False).count()==1
            assert page.locator('[data-camera-profile][aria-label$="Availability unknown"]').count()==4
            assert page.locator('.row-dots .occupied, .row-dots .free').count()==0
            page.reload(wait_until='domcontentloaded')
            page.wait_for_selector('[data-camera-profile]')
            assert page.locator('[data-camera-profile]').count()==4
            print(f'Clean root, {viewport["width"]}x{viewport["height"]}: 4 camera profile markers, 8 public viewing markers, no fabricated observations.')
            context.close()
        context=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
        context.add_init_script("""const original=HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext=function(kind,...args){if(String(kind).startsWith('webgl'))return null;return original.call(this,kind,...args)}""")
        page=context.new_page()
        page.goto(args.url,wait_until='domcontentloaded')
        page.get_by_role('region',name='Moscow camera area overview').wait_for()
        assert page.locator('[data-fallback-profile]').count()==4
        assert page.locator('[data-fallback-view]').count()==8
        assert page.locator('.fallback-plot').is_visible()
        print('No WebGL: independent geographic overview displays all twelve camera area markers.')
        context.close()
    finally:browser.close()
