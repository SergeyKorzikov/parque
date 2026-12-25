import unittest
from public_players import discover_media, clean
from background_discovery import batch,probe_dash_pair
from render_public import route_allowed

BASE='https://public.example/moscow/'
class TestPublicPlayers(unittest.TestCase):
    def test_protocols_lazy_and_json(self):
        html='''<iframe data-src="https://open.ivideon.com/embed/v2/?server=123&camera=1"></iframe>
        <iframe data-lazy-src="https://rtsp.me/embed/example/"></iframe>
        <iframe src="https://www.youtube.com/embed/example"></iframe>
        <video><source src="//public.example/cam.mpd" type="application/dash+xml" /></video>
        <img src="/static.jpg"><img data-snapshot-url="/latest.jpg" />
        <img src="/stream.mjpeg">
        <script>const player={file:"https:\\/\\/stream.example\\/index.m3u8"}</script>'''
        result=discover_media(BASE,html)
        self.assertEqual({(r.kind,r.adapter) for r in result},{
            ('player','ivideon'),('player','rtsp-me'),('view-only','youtube'),
            ('dash','direct-dash'),('snapshot','explicit-snapshot'),('mjpeg','direct-mjpeg'),('hls','direct-hls')})
        self.assertFalse(any('static.jpg' in r.url for r in result))
    def test_signed_credentials_archive_and_direct_devices_excluded(self):
        html='''<video src="https://public.example/stream.m3u8?token=s"></video>
        <iframe src="https://rtsp.me/embed/example?auth=s"></iframe>
        <video src="https://user:password@public.example/stream.m3u8"></video>
        <video src="https://192.168.1.1/stream.m3u8"></video>
        <video src="https://public.example/archive/stream.m3u8"></video>
        <video src="http://public.example/stream.m3u8"></video>'''
        self.assertEqual(discover_media(BASE,html),[])
        self.assertIsNone(clean(BASE,'https://public.example/x.m3u8?secret=1'))
    def test_player_reference_not_direct_address_or_video(self):
        class Browser:
            def fetch(self,_):
                return 200,'<iframe src="https://www.youtube.com/embed/example"></iframe><video src="https://stream.example/a.mpd">'
        result=batch(BASE,Browser(),set(),limit=1)
        self.assertEqual(result['candidate_addresses'],1)
        self.assertEqual(result['player_references'],1)
        self.assertNotIn('embed/example',str(result))
        self.assertNotIn('a.mpd',str(result))
    def test_dash_dynamic_advances_no_segments(self):
        def mpd(sec,n):
            return f'<MPD type="dynamic" publishTime="2026-12-25T10:00:{sec}Z"><Period><SegmentTemplate startNumber="{n}"/></Period></MPD>'
        class Browser:
            def __init__(self,values):self.values=iter(values)
            def fetch(self,_):return 200,next(self.values)
        u='https://hls-pik.cdnvideo.ru/manifest.mpd'
        self.assertEqual(probe_dash_pair(Browser([mpd('00',1),mpd('12',2)]),u,wait=0),'advancing-dash-manifest')
        self.assertEqual(probe_dash_pair(Browser([mpd('00',1),mpd('12',1)]),u,wait=0),'not-advancing')
        self.assertEqual(probe_dash_pair(Browser(['<MPD type="static"/>']),u,wait=0),'first-not-open-live')
        self.assertEqual(probe_dash_pair(Browser(['<MPD type="dynamic"><ContentProtection/></MPD>']),u,wait=0),'first-encrypted')
    def test_browser_routes(self):
        self.assertTrue(route_allowed(BASE,BASE,'GET','document',True,set()))
        self.assertTrue(route_allowed(BASE,'https://public.example/script.js','GET','script',False,set()))
        self.assertFalse(route_allowed(BASE,'https://public.example/a.m3u8','GET','fetch',False,set()))
        self.assertFalse(route_allowed(BASE,'https://public.example/abc','POST','xhr',False,set()))
        self.assertFalse(route_allowed(BASE,'https://other.example/player','GET','document',False,set()))
        self.assertFalse(route_allowed(BASE,'https://other.example/script.js','GET','script',False,set()))
        self.assertFalse(route_allowed(BASE,'https://public.example/api?token=s','GET','xhr',False,set()))
