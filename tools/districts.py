"""Count unique OSM camera candidates and whether their records publish links.
No device addresses are inferred and no connections to devices are made.
"""
from collections import Counter
import json,sys
import osmium as osm
from shapely import Point, LineString
from shapely.ops import polygonize,unary_union
from shapely.prepared import prep

def records(path):
    return osm.FileProcessor(path,osm.osm.NODE).with_filter(osm.filter.TagFilter(('man_made','surveillance'),('amenity','webcam')))

def areas(path):
    rels={}
    for r in osm.FileProcessor(path,osm.osm.RELATION).with_filter(osm.filter.TagFilter(('admin_level','5'))):
        name=r.tags.get('name','')
        if name.endswith(' административный округ'):
            rels[name]={m.ref:m.role for m in r.members if m.type=='w'}
    ways={w.id:[n.ref for n in w.nodes] for w in osm.FileProcessor(path,osm.osm.WAY).with_filter(
        osm.filter.IdFilter({i for rel in rels.values() for i in rel}))}
    nodes={n.id:(n.location.lon,n.location.lat) for n in osm.FileProcessor(path,osm.osm.NODE).with_filter(
        osm.filter.IdFilter({i for way in ways.values() for i in way}))}
    result={}
    for name,rel in rels.items():
        def shape(inner):
            lines=[LineString([nodes[n] for n in ways[i]]) for i,role in rel.items() if (role=='inner')==inner]
            return unary_union(list(polygonize(lines)))
        poly=shape(False).difference(shape(True))
        if not poly.is_empty and 36.7<poly.centroid.x<38.2 and 54.98<poly.centroid.y<56.2:
            if not poly.is_valid:raise ValueError(name)
            result[name]=prep(poly)
    if len(result)!=12:raise ValueError(list(result))
    return result

def report(path):
    districts=areas(path)
    counts={name:Counter() for name in districts}
    seen=set()
    for node in records(path):
        x,y=node.location.lon,node.location.lat
        if not (36.7<x<38.2 and 54.98<y<56.2):continue
        point=Point(x,y)
        district=next((n for n,d in districts.items() if d.contains(point)),None)
        if not district or node.id in seen:continue
        seen.add(node.id)
        c=counts[district]
        c['records']+=1
        kind=node.tags.get('surveillance:type','')
        if kind and kind not in ['camera','webcam']:
            c['other_type']+=1
            continue
        if kind or 'camera:type' in node.tags or node.tags.get('amenity')=='webcam':c['explicit_camera']+=1
        links=[t.v for t in node.tags if any(key in t.k for key in ['url','website','webcam','stream']) and t.v.startswith(('http://','https://'))]
        if links:c['link_fields']+=1
        if any('.m3u8' in link.lower() for link in links):c['hls']+=1
    return counts

if __name__=='__main__':
    print(json.dumps(report(sys.argv[1]),ensure_ascii=False,indent=2,sort_keys=True))
