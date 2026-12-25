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

    def test_rotation_checks_all_roots_and_districts(self):
        from background_discovery import SOURCES, DISTRICT_ROOTS, schedule_roots
        count=len(SOURCES)
        visited={index for hour in range((count+4)//5)
                 for index,_ in schedule_roots(hour,5)}
        self.assertEqual(visited,set(range(count)))
        self.assertEqual(len(DISTRICT_ROOTS),12)
        self.assertTrue(set(DISTRICT_ROOTS.values()).issubset(SOURCES))

    def test_cross_catalog_dedup_preserves_video_evidence(self):
        from background_discovery import merge_batches
        row={'fingerprint':key(PUBLIC),'catalog':HOD,'provider':'rtsp2.videocam.online',
             'status':'reviewed-profile','sample_status':'decoded'}
        nextrow={k:v for k,v in row.items() if k!='sample_status'}
        nextrow['catalog']='https://camrealtime.ru/moskva/'
        result=merge_batches([
            {'catalog':HOD,'pages_checked':1,'candidates':[row]},
            {'catalog':nextrow['catalog'],'pages_checked':2,'candidates':[nextrow]},
        ])
        self.assertEqual(result['candidate_addresses'],1)
        self.assertEqual(result['reviewed_sampled'],1)
        self.assertEqual(result['pages_checked'],3)
        self.assertEqual(len(result['candidates'][0]['catalogs']),2)
        self.assertNotIn(PUBLIC,str(result))

    def test_provider_moscow_card_scope(self):
        from background_discovery import VENDOR
        links,_=extract(VENDOR,'''<div class="elementor-container">
          <a href="https://videocam.online/Object/mrgroup.php?id=example.stream">Москва example</a>
          </div><div class="elementor-container">
          <a href="https://videocam.online/Object/mrgroup.php?id=region.stream">МО Регион</a>
          </div><a href="https://unreviewed.example/camera">Москва</a>''')
        self.assertEqual(len(links),1)
        self.assertTrue(next(iter(links)).endswith('example.stream'))
