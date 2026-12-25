import hashlib,json,unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import catalog
from screen import merge

class CatalogTest(unittest.TestCase):
    def test_hosts(self):
        for url in ['http://camrealtime.ru/', 'https://camrealtime.ru.evil.example/',
                    'https://camrealtime.ru@127.0.0.1/', 'https://camrealtime.ru:1234/']:
            self.assertFalse(catalog.allowed(url))

    def test_no_private_segment(self):
        url=catalog.PAGES[0]
        with patch('requests.get') as get:
            response=get.return_value.__enter__.return_value
            response.is_redirect=False
            response.iter_content.return_value=[b'#EXTM3U\n#EXTINF:3\nhttps://127.0.0.1/a.ts']
            self.assertIsNone(catalog.sample(url)[1])
            get.assert_called_once()

    def test_playlist_time_per_segment(self):
        rows=catalog.media_segments("""#EXTM3U
#EXT-X-PROGRAM-DATE-TIME:2026-12-25T10:00:00+03:00
#EXTINF:4,
a.ts
#EXTINF:4,
b.ts
#EXT-X-DISCONTINUITY
#EXTINF:4,
c.ts
""")
        now=datetime(2026,12,25,7,0,10,tzinfo=timezone.utc)
        self.assertEqual(rows[1][1].isoformat(),'2026-12-25T10:00:04+03:00')
        self.assertEqual(catalog.timeline_status(rows[1][1],now),'recent')
        self.assertEqual(catalog.timeline_status(rows[0][1],datetime(2026,12,25,7,3,tzinfo=timezone.utc)),'stale')
        self.assertEqual(catalog.timeline_status(rows[1][1],datetime(2026,12,25,6,59,tzinfo=timezone.utc)),'future')
        self.assertIsNone(rows[2][1])

    def test_repeat(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            key=hashlib.sha256(b'a').hexdigest()
            (path/'results.json').write_text(json.dumps([dict(key=key,status='decoded',timestamp=False)]))
            (path/(key+'.jpg')).write_bytes(b'same')
            self.assertEqual(len(merge([path,path])[key]['frames']),1)

class MoscowTest(unittest.TestCase):
    def test_only_advertised_links(self):
        from moscow_catalog import parse,OKO
        links,feeds=parse(OKO,'''<a href="/moskva-test/">view</a><iframe src="https://example.org/"></iframe>
            <video src="https://rtsp2.videocam.online/demo/playlist.m3u8"></video>
            <video src="https://rtsp2.videocam.online/demo/playlist.m3u8?token=secret"></video>''')
        self.assertEqual(links,{'https://www.webcam-oko.ru/moskva-test/'})
        self.assertEqual(feeds,{'https://rtsp2.videocam.online/demo/playlist.m3u8'})

class TestImageMedia(unittest.TestCase):
    def test_bounded_snapshot_and_mjpeg(self):
        from catalog import decode_still,first_jpeg
        import cv2 as cv
        import numpy as np
        ok,encoded=cv.imencode('.jpg',np.zeros((48,64,3),np.uint8))
        self.assertTrue(ok)
        data=encoded.tobytes()
        self.assertEqual(decode_still(data).shape,(48,64,3))
        self.assertEqual(first_jpeg(b'--test\r\nContent-Type: image/jpeg\r\n\r\n'+data+b'--end'),data)
        self.assertIsNone(first_jpeg(data[:-3]))
        self.assertIsNone(decode_still(b'invalid'))
