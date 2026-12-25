import unittest
from unittest.mock import patch
from background_discovery import batch, key, HOD, extract, PublicCatalog

PUBLIC = 'https://rtsp2.videocam.online/demo/playlist.m3u8'
HTML = f'<video src="{PUBLIC}"></video><video src="{PUBLIC}"></video>'


class BackgroundDiscoveryTest(unittest.TestCase):
    def test_no_doubles_and_no_unreviewed_video(self):
        class Browser:
            def fetch(self, _):
                return 200, HTML
        with patch('background_discovery.sample') as sample:
            report = batch(HOD, Browser(), set(), video_check=True)
            sample.assert_not_called()
        self.assertEqual(report['candidate_addresses'], 1)
        row = report['candidates'][0]
        self.assertEqual(row['fingerprint'], key(PUBLIC))
        self.assertEqual(row['status'], 'candidate')
        self.assertNotIn(PUBLIC, str(report))

    def test_reviewed_video_can_be_checked(self):
        class Browser:
            def fetch(self, _):
                return 200, HTML
        with patch('background_discovery.sample', return_value=({'status':'http-503'}, None)) as sample:
            report = batch(HOD, Browser(), {key(PUBLIC)}, video_check=True)
            sample.assert_called_once_with(PUBLIC)
        self.assertEqual(report['candidates'][0]['sample_status'], 'http-503')

    def test_link_scope(self):
        links, _ = extract(HOD, '<a href="https://www.hodstroitelstva.ru/spb/index.php/construction-photos/200-project">ok</a><a href="https://other.example/camera">no</a>')
        self.assertEqual(len(links), 1)

    def test_robots_disallow(self):
        client = PublicCatalog()
        with patch.object(client, 'get', return_value=(200, 'User-agent: *\nDisallow: /')) as get:
            result = client.fetch(HOD)
        get.assert_called_once()
        self.assertEqual(result[0], 'robots-or-unavailable')
