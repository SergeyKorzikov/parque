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

    def test_canonical_pagination_and_player_links(self):
        from background_discovery import extract
        root='https://world-cam.ru/cams/moscow-webcam-online/'
        page=root+'?SECTION_CODE=moscow-webcam-online&PAGEN_1=2'
        detail=root+'foo/'
        player='https://videocam.online/wowza2.php?id=sample.stream'
        links,_=extract(root,f'<a href="{page}#params">page</a><a href="{detail}#countries">detail</a><a href="{detail}#params">again</a><a href="{root}?param=active_from">sort</a><iframe src="{player}"></iframe><iframe src="https://video.example/secret"></iframe><iframe src="https://videocam.online/wowza2.php?token=no"></iframe>')
        self.assertEqual(links,{page,detail,player})

    def test_unknown_provider_is_review_only(self):
        candidate='https://public.example/live/stream.m3u8'
        class Browser:
            def fetch(self,_):return 200, f'<video src="{candidate}"></video>'
        urls={}
        result=batch(HOD,Browser(),set(),transient=urls)
        self.assertEqual(result['candidate_addresses'],1)
        self.assertEqual(result['candidates'][0]['status'],'provider-review')
        self.assertEqual(urls,{})
        self.assertNotIn(candidate,str(result))

    def test_manifest_sequence_is_transport_only(self):
        from background_discovery import probe_manifest_pair, audit_transient
        def body(seq):return f'#EXTM3U\n#EXT-X-MEDIA-SEQUENCE:{seq}\n#EXTINF:6,\n{seq}.ts\n'
        class Browser:
            def __init__(self,values):self.values=iter(values)
            def fetch(self,_):return 200, next(self.values)
        self.assertEqual(probe_manifest_pair(Browser([body(1),body(2)]),PUBLIC,wait=0),'advancing-manifest')
        self.assertEqual(probe_manifest_pair(Browser([body(1),body(1)]),PUBLIC,wait=0),'not-advancing')
        self.assertEqual(probe_manifest_pair(Browser(['#EXTM3U\n#EXT-X-ENDLIST']),PUBLIC,wait=0),'first-not-open-live')
        self.assertEqual(probe_manifest_pair(Browser([]),PUBLIC+'?token=secret',wait=0),'first-unreviewed')
        summary={'candidates':[{'fingerprint':key(PUBLIC),'status':'candidate','provider':'rtsp2.videocam.online'}]}
        with patch('background_discovery.probe_manifest_pair',return_value='advancing-manifest'),patch('background_discovery.sample') as sample:
            audit_transient(summary,{key(PUBLIC):PUBLIC},Browser([]),set(),True,True,0)
            sample.assert_not_called()
        self.assertEqual(summary['advancing_manifests'],1)
        self.assertEqual(summary['reviewed_sampled'],0)
        self.assertEqual(summary['candidates'][0]['status'],'candidate')
        self.assertNotIn(PUBLIC,str(summary))

    def test_parallel_roots_dedup_transient_and_keep_order(self):
        from background_discovery import scan_plan,SOURCES
        class Browser:
            def fetch(self,_):return 200,HTML
        plan=[(0,1),(2,1),(5,1)]
        reports,urls=scan_plan(plan,Browser(),set(),1,workers=3)
        self.assertEqual([row['catalog'] for row in reports],[SOURCES[i] for i,_ in plan])
        self.assertEqual(urls,{key(PUBLIC):PUBLIC})
        self.assertTrue(all(row['candidate_addresses']==1 for row in reports))

    def test_public_listing_has_no_player_or_query_tokens_and_skips_known(self):
        from background_discovery import safe_listing,audit_transient
        root='https://world-cam.ru/cams/moscow-webcam-online/'
        self.assertEqual(safe_listing('https://videocam.online/wowza2.php?id=secret',root),root)
        self.assertEqual(safe_listing(root+'park/?token=secret',root),root+'park/')
        summary={'candidates':[{'fingerprint':key(PUBLIC),'status':'candidate'}]}
        with patch('background_discovery.probe_manifest_pair') as probe:
            audit_transient(summary,{key(PUBLIC):PUBLIC},None,set(),False,True,0,{key(PUBLIC)})
            probe.assert_not_called()
        self.assertTrue(summary['candidates'][0]['previously_verified_view'])
        self.assertEqual(summary['manifest_probed'],0)

    def test_public_moscow_catalog_links_scope(self):
        from background_discovery import safe_listing
        root='https://podmoscowe.ru/veb-kamery/moskva/'
        outdoor='https://podmoscowe.ru/veb-kamery-moskvy-example/'
        parking_player='https://rtsp.ru/player/example'
        links,_=extract(root,f"""
          <a href="{outdoor}">Улица</a>
          <a href="/veb-kamery/moskva/page/2/">Далее</a>
          <a href="/veb-kamery-moskvy-office/">Столовая</a>
          <a href="/veb-kamery-zaprudni/">Улица</a>
          <iframe src="{parking_player}"></iframe>
          <iframe src="https://rtsp.ru/player/private?token=secret"></iframe>
          <iframe src="https://cameras.inetcom.ru/player/example"></iframe>
        """)
        self.assertEqual(links,{outdoor,root+'page/2/',parking_player,'https://cameras.inetcom.ru/player/example'})
        self.assertEqual(safe_listing(parking_player,root),root)
        guide='https://camguide.net/ru/europe/russia/moscow/'
        links,_=extract(guide,f'<a href="{guide}city-view/">View</a><a href="https://camguide.net/ru/europe/russia/kazan/view/">Other city</a>')
        self.assertEqual(links,{guide+'city-view/'})

    def test_listing_cache_does_not_cache_live_manifest(self):
        client=PublicCatalog()
        with patch.object(client,'fetch',side_effect=[(200,'page'),(200,'first'),(200,'second')]) as fetch:
            self.assertEqual(client.fetch_listing(HOD),(200,set(),{}))
            self.assertEqual(client.fetch_listing(HOD+'#anchor'),(200,set(),{}))
            self.assertEqual(client.fetch(PUBLIC),(200,'first'))
            self.assertEqual(client.fetch(PUBLIC),(200,'second'))
        self.assertEqual(fetch.call_count,3)
        self.assertEqual(len(client.listing_cache),1)

    def test_probe_order_prioritizes_unchecked_over_repeated(self):
        from background_discovery import probe_order
        old={f'old{k:03d}' for k in range(60)}
        new={'new-1','new-2'}
        attempts={fp:4 for fp in old}
        result=probe_order(old|new,52,attempts)
        self.assertEqual(set(result[:2]),new)
        self.assertEqual(len(result),48)
        self.assertEqual(len(set(result)),48)

    def test_carsapa_and_webcamera24_public_scope(self):
        from background_discovery import CARSAPA, WEBCAMERA24_MOSCOW
        links,_=extract(CARSAPA, '<a href="/camera/moscow/115/">traffic</a><a href="/camera/kazan/115/">other city</a><a href="/camera/moscow/116/?token=secret">protected</a>')
        self.assertEqual(links,{CARSAPA+'115/'})
        links,_=extract(WEBCAMERA24_MOSCOW, '<a href="/ru/countries/russia/vao/">district</a><a href="/ru/camera/russia/sample/">Улица, Москва</a><a href="/ru/camera/russia/region/">Улица, Подольск</a><a href="/ru/camera/russia/shop/">Магазин на улице</a><a href="/ru/countries/russia/kazan/">other</a>')
        self.assertEqual(links,{'https://webcamera24.com/ru/countries/russia/vao/','https://webcamera24.com/ru/camera/russia/sample/'})
