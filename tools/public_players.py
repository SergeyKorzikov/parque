"""Extract explicitly published public media declarations, without executing JS.

A media declaration or player URL is a discovery lead, never a verified camera.
No device addresses, auth, signed links, downloads from video platforms, or
guessed provider endpoints. Keep the returned addresses in process memory only.
"""
from html import unescape
from urllib.parse import urljoin, urlsplit, parse_qs
from ipaddress import ip_address
from bs4 import BeautifulSoup
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Media:
    url: str
    kind: str
    adapter: str

# The first set is eligible for ordinary public embedded-player-page inspection.
# Platform video players are recorded separately, not scraped for media URLs.
PLAYER_HOSTS = {
    'videocam.online':'videocam',
    'open.ivideon.com':'ivideon',
    'video.enforta.ru':'enforta',
    'rtsp.me':'rtsp-me',
    'rtsp.ru':'rtsp-ru',
    'monitoring.timetechnology.ru':'time-technology',
    'cameras.inetcom.ru':'inetcom',
    'ipeye.ru':'ipeye',
    'www.ipeye.ru':'ipeye',
    'www.ipcamlive.com':'ipcamlive',
    'ipcamlive.com':'ipcamlive',
}
VIEW_ONLY = {
    'www.youtube.com':'youtube', 'www.youtube-nocookie.com':'youtube',
    'rutube.ru':'rutube', 'vk.com':'vk-video', 'vkvideo.ru':'vk-video',
    'runtime.strm.yandex.ru':'yandex-video',
}
SECRET_KEYS = {
    'token','key','password','pass','auth','authorization','signature','sig',
    'session','access_token','accesskey','access_key','secret','credential',
    'hash','jwt','expires','expire','api_key','apikey','ticket','code',
}
BLOCKED_WORDS = re.compile(r'(?:^|/)(?:archive|archives|vod|recordings?|private|login|account)(?:/|$)',re.I)

def clean(base, value, query=False):
    """Resolve explicitly declared HTTPS URLs only; never strip a signature."""
    if not isinstance(value,str) or not value.strip() or len(value)>4096:return None
    value=unescape(value.strip()).replace(r'\/','/').replace(r'\u002f','/').replace(r'\u002F','/').replace(r'\u003a',':').replace(r'\u003A',':')
    if any(c.isspace() for c in value) or '\\' in value:return None
    try:
        p=urlsplit(urljoin(base,value))
        if p.scheme!='https' or not p.hostname or p.username or p.password or p.fragment:return None
        if '.' not in p.hostname or p.hostname.endswith(('.local','.internal','.localhost')):return None
        try:
            ip_address(p.hostname)
            return None
        except ValueError:pass
        if p.port not in (None,443) and not (p.hostname=='hls-spb03.timetechnology.ru' and p.port==8080):return None
        if BLOCKED_WORDS.search(p.path) or '.mp4/' in p.path.lower():return None
        if p.query and not query:return None
        if set(k.lower() for k in parse_qs(p.query,keep_blank_values=True)) & SECRET_KEYS:return None
        return p.geturl()
    except ValueError:return None

def direct(base, value, mime='', snapshot=False):
    u=clean(base,value)
    if not u:return None
    path=urlsplit(u).path.lower()
    mime=(mime or '').lower().split(';',1)[0].strip()
    if path.endswith('.m3u8') or mime in ('application/x-mpegurl','application/vnd.apple.mpegurl'):
        if not path.endswith('.m3u8'):return None # endpoint without extension remains manual review
        return Media(u,'hls','direct-hls')
    if path.endswith('.mpd') or mime=='application/dash+xml':
        if not path.endswith('.mpd'):return None
        return Media(u,'dash','direct-dash')
    if path.endswith(('.mjpg','.mjpeg')) or mime=='multipart/x-mixed-replace':
        return Media(u,'mjpeg','direct-mjpeg')
    if snapshot and path.endswith(('.jpg','.jpeg','.png','.webp')):
        return Media(u,'snapshot','explicit-snapshot')
    return None

def player(base,value):
    u=clean(base,value,query=True)
    if not u:return None
    p=urlsplit(u)
    host=p.hostname
    if host in PLAYER_HOSTS:
        # Only advertised player paths, not provider root, account, or admin.
        if p.path in ('','/') and not p.query:return None
        return Media(u,'player',PLAYER_HOSTS[host])
    if host in VIEW_ONLY:
        path=p.path.lower()
        if host in ('www.youtube.com','www.youtube-nocookie.com') and not path.startswith('/embed/'):return None
        if host=='rutube.ru' and not path.startswith('/play/embed/'):return None
        if host in ('vk.com','vkvideo.ru') and 'video_ext' not in path:return None
        return Media(u,'view-only',VIEW_ONLY[host])
    if host=='www.geocam.ru' and p.path=='/js/player/playerjs.html':
        return Media(u,'player','geocam-player')
    return None

def discover_media(base,html):
    """Handle HTML5, lazy embeds, inline quoted media and player configuration."""
    found={}
    def add(ref):
        if ref:found.setdefault(ref.url,ref)
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup.select('video,source,iframe,embed,object,img,[data-player],[data-iframe],[data-video],[data-hls],[data-stream],[data-snapshot-url]'):
        mime=tag.get('type','')
        for attr in ('src','data','data-src','data-lazy-src','data-url','data-player','data-iframe','data-video','data-hls','data-stream','data-snapshot-url'):
            value=tag.get(attr)
            if not isinstance(value,str):continue
            # Still images are accepted only with an explicit snapshot declaration.
            add(direct(base,value,mime,attr=='data-snapshot-url'))
            if tag.name in ('iframe','embed','object') or attr in ('data-player','data-iframe','data-video','data-src','data-lazy-src','data-url'):
                add(player(base,value))
    # Public HTML player configuration often stores complete media URLs in
    # quoted strings, including protocol-relative and JSON-escaped values.
    decoded=unescape(html).replace(r'\/','/').replace(r'\u002f','/').replace(r'\u002F','/').replace(r'\u003a',':').replace(r'\u003A',':')
    for match in re.finditer(r"""(["'])(?P<url>(?:https://|//)[^"'<>\s]+)\1""",decoded):
        add(direct(base,match.group('url')))
    # A relative URL or embed in a named player configuration is explicit.
    for match in re.finditer(r"""(?i)(?:["']?(?:file|source|streamUrl|hlsUrl|dashUrl|playerUrl|embedUrl|snapshotUrl)["']?)\s*[:=]\s*["']([^"'<>\s]+)["']""",decoded):
        value=match.group(1)
        add(direct(base,value,snapshot='snapshoturl' in match.group(0).lower()))
        add(player(base,value))
    # GeoCam advertises its media in a playerjs file parameter. This is
    # direct public config, not network interception or an invented endpoint.
    for ref in list(found.values()):
        if ref.adapter=='geocam-player':
            for value in parse_qs(urlsplit(ref.url).query).get('file',[]):
                add(direct(ref.url,value))
    return list(found.values())
