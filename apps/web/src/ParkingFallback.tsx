import {forwardRef,useEffect,useImperativeHandle,useRef,useState} from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {DISCOVERY_MIN_ZOOM,START,START_ZOOM,type Parking,type Coordinates} from './domain'
import {decodeParkingTile,visibleTileKeys,TILEJSON,tileTemplate,tileUrl} from './parkingTiles'
import type {Layers,MapHandle,Viewport} from './MapView'
import type {Live} from './useRow'
type Props = {live:Live[];layers:Layers;selected:Parking|null;onSelect:(p:Parking|null)=>void;onVisible:(p:Parking[])=>void;onViewport:(v:Viewport)=>void}
const latLng=([lng,lat]:Coordinates):L.LatLngExpression=>[lat,lng]
const pin=L.divIcon({className:'fallback-parking-pin',html:'P',iconSize:[22,22],iconAnchor:[11,11]})

/** A real geographic parking map, independently of WebGL. No camera locations. */
export const ParkingFallback=forwardRef<MapHandle,Props>(function ParkingFallback(props,ref){
  const element=useRef<HTMLDivElement>(null)
  const map=useRef<L.Map|null>(null)
  const parking=useRef<L.LayerGroup|null>(null)
  const observation=useRef<L.LayerGroup|null>(null)
  const where=useRef<L.CircleMarker|null>(null)
  const refresh=useRef<()=>void>(()=>{})
  const latest=useRef(props);latest.current=props
  const [error,setError]=useState('')
  useImperativeHandle(ref,()=>({
    zoom:delta=>{const m=map.current;if(m)m.setZoom(m.getZoom()+delta)},
    fly:(center,z)=>map.current?.flyTo(latLng(center),z??17),
    locate:center=>{
      const m=map.current;if(!m)return
      where.current?.remove();where.current=L.circleMarker(latLng(center),{radius:8,color:'#e9edf1',fillColor:'#777e86',fillOpacity:1}).addTo(m)
      m.flyTo(latLng(center),16)
    },
    reset:()=>map.current?.setView(latLng(START),START_ZOOM),
  }),[])
  useEffect(()=>{
    if(!element.current)return
    const m=L.map(element.current,{zoomControl:false,minZoom:1,maxZoom:19,attributionControl:true,worldCopyJump:false}).setView(latLng(START),START_ZOOM)
    map.current=m
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,noWrap:true,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(m)
    m.attributionControl.addAttribution('Parking data: <a href="https://openfreemap.org/">OpenFreeMap</a> / OpenMapTiles')
    parking.current=L.layerGroup().addTo(m)
    observation.current=L.layerGroup().addTo(m)
    let stopped=false,request:AbortController|undefined,template:string|undefined,timer=0
    const load=async()=>{
      request?.abort()
      const ctl=new AbortController();request=ctl
      const b=m.getBounds(),c=m.getCenter(),zoom=m.getZoom()
      const bounds:[number,number,number,number]=[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()]
      latest.current.onViewport({center:[c.lng,c.lat],zoom,bounds})
      parking.current?.clearLayers()
      latest.current.onVisible([])
      setError('')
      if(!latest.current.layers.discovery||zoom<DISCOVERY_MIN_ZOOM)return
      const keys=visibleTileKeys(bounds)
      if(!keys.length){setError('Zoom in to load parking locations.');return}
      try{
        if(!template){
          const res=await fetch(TILEJSON,{signal:ctl.signal})
          if(!res.ok)throw Error('Map metadata unavailable')
          template=tileTemplate(await res.json())
        }
        const chunks=await Promise.allSettled(keys.map(async key=>{
          const res=await fetch(tileUrl(template!,key),{signal:ctl.signal})
          if(!res.ok)throw Error('Parking tile unavailable')
          return decodeParkingTile(await res.arrayBuffer(),key)
        }))
        if(stopped||ctl.signal.aborted)return
        const unique=new Map<string,Parking>()
        for(const r of chunks)if(r.status==='fulfilled')for(const p of r.value)if(b.contains(latLng(p.coordinates)))unique.set(p.id,p)
        const rows=[...unique.values()].sort((a,b)=>c.distanceTo(latLng(a.coordinates))-c.distanceTo(latLng(b.coordinates)))
        for(const p of rows)L.marker(latLng(p.coordinates),{icon:pin,title:p.name,alt:p.name}).on('click',()=>latest.current.onSelect(p)).addTo(parking.current!)
        latest.current.onVisible(rows)
        if(chunks.some(r=>r.status==='rejected'))setError('Some parking map data could not load. Move the map to retry.')
      }catch{if(!stopped&&!ctl.signal.aborted)setError('Parking map data unavailable. Move the map to retry.')}
    }
    const schedule=()=>{clearTimeout(timer);timer=window.setTimeout(()=>void load(),180)}
    refresh.current=schedule
    m.on('moveend',schedule)
    const resize=new ResizeObserver(()=>{m.invalidateSize();schedule()});resize.observe(element.current)
    schedule()
    return ()=>{stopped=true;clearTimeout(timer);request?.abort();resize.disconnect();m.remove();map.current=null;parking.current=null;observation.current=null;refresh.current=()=>{}}
  },[])
  useEffect(()=>refresh.current(),[props.layers.discovery])
  useEffect(()=>{
    const group=observation.current
    if(!group)return
    group.clearLayers()
    if(!props.layers.availability)return
    for(const {profile,reading} of props.live){
      if(!reading)continue
      const occupied=reading.states.filter(s=>s==='occupied').length,free=reading.states.filter(s=>s==='free').length
      if(!occupied&&!free)continue
      const el=document.createElement('span');el.dataset.parkingObservation=profile.id;el.className='fallback-observation '+(occupied?'occupied':'free');el.textContent=occupied?occupied+' occupied':free+' free'
      const marker=L.marker(latLng(profile.area),{icon:L.divIcon({className:'fallback-observation-wrap',html:el,iconSize:[100,26],iconAnchor:[50,13]}),title:profile.name+' · recent observation · approximate area'})
      marker.on('click',()=>map.current?.flyTo(latLng(profile.area),16)).addTo(group)
    }
  },[props.live,props.layers.availability])
  return <div className="parking-fallback" aria-label="Interactive parking map"><div className="parking-raster" ref={element}/>{error&&<div className="parking-fallback-error" role="status">{error}</div>}</div>
})
