import type {Live} from './useRow'
import {publicViews} from './publicViews'
import {overviewBounds} from './cameraHome'
import {SG} from './hdb'
import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react'
import * as maplibregl from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import type { Map as MapLibreMap, GeoJSONSource, MapMouseEvent } from 'maplibre-gl'
import { BASEMAP, DEMO_BOUNDS, DEMO_CENTER, DEMO_COVERAGE, DEMO_PARKING, DISCOVERY_MIN_ZOOM, START, START_ZOOM, fromTilePoint, toGeoJSON, type Coordinates, type Mode, type Parking } from './domain'

export type Layers = { discovery: boolean; availability: boolean; coverage: boolean }
export type MapState = 'loading' | 'ready' | 'degraded' | 'unavailable'
export type Viewport = { center: Coordinates; zoom: number; bounds?:[number,number,number,number] }
export interface MapHandle {
  zoom: (delta: number) => void
  fly: (center: Coordinates, zoom?: number) => void
  locate: (center: Coordinates) => void
  reset: () => void
}
type Props = {
  live:Live[]
  sg:boolean; stations:Parking[]; mode: Mode; layers: Layers; selected: Parking | null
  onSelect: (parking: Parking | null) => void
  onVisible: (parking: Parking[]) => void
  onViewport: (viewport: Viewport) => void
  onState: (state: MapState) => void
}
// Explicit worker asset ensures Vite emits it under the same GitHub Pages base.
maplibregl.setWorkerUrl(workerUrl)

const ids = { real: 'parque-real-parking', realLabel: 'parque-real-label', demo: 'parque-demo-discovery', demoLabel: 'parque-demo-label', availability: 'parque-demo-availability', coverage: 'parque-demo-coverage', outline: 'parque-demo-outline', selection: 'parque-selection' }
const empty = toGeoJSON([])

function fitDemo(map: MapLibreMap, duration = 750) {
  const narrow = map.getContainer().clientWidth < 600
  const padding = narrow ? { top: 57, right: 58, bottom: 115, left: 18 } : { top: 60, right: 70, bottom: 115, left: 35 }
  map.fitBounds(DEMO_BOUNDS, { padding, maxZoom: 17, duration, essential: false })
}

/** Home must display the reviewed Moscow camera areas before any feed is connected. */
function fitCameras(map: MapLibreMap,duration=0){
  map.resize()
  const narrow=map.getContainer().clientWidth<700
  const padding=narrow?{top:65,right:75,bottom:58,left:75}:{top:75,right:100,bottom:75,left:100}
  map.fitBounds(overviewBounds,{padding,maxZoom:11,duration,bearing:0,pitch:0,essential:false})
}

function tuneBasemap(map: MapLibreMap) {
  // Neutral, slightly brighter street detail keeps the status colors visually distinct.
  const paint: Array<[string, Parameters<MapLibreMap['setPaintProperty']>[1], string]> = [
    ['background', 'background-color', '#202225'], ['water', 'fill-color', '#181b1e'],
    ['building', 'fill-color', '#25282b'], ['building', 'fill-outline-color', '#34373a'],
    ['landuse_residential', 'fill-color', '#242629'], ['landuse_park', 'fill-color', '#272a2c'],
    ['highway_minor', 'line-color', '#3a3d40'], ['highway_path', 'line-color', '#373a3e'],
    ['highway_major_inner', 'line-color', '#44474b'], ['highway_major_casing', 'line-color', '#53565a'],
    ['highway_motorway_inner', 'line-color', '#4a4d51'], ['highway_name_other', 'text-color', '#a1a5a9'],
    ['highway_name_motorway', 'text-color', '#a1a5a9'],
  ]
  for (const [layer, property, value] of paint) if (map.getLayer(layer)) map.setPaintProperty(layer, property, value)
  for (const layer of map.getStyle().layers) {
    if (layer.type === 'symbol' && layer.id.startsWith('place_')) map.setPaintProperty(layer.id, 'text-color', '#b0b4b8')
  }
}

function addLayers(map: MapLibreMap) {
  // Source/layer schema verified from the provider's TileJSON and a Moscow z14 tile.
  if (map.getSource('openmaptiles')) {
    map.addLayer({
      id: ids.real, source: 'openmaptiles', 'source-layer': 'poi', type: 'circle', minzoom: DISCOVERY_MIN_ZOOM,
      filter: ['==', ['get', 'subclass'], 'parking'],
      paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 14, 9, 17, 12], 'circle-color': '#444950', 'circle-stroke-color': '#a6adb4', 'circle-stroke-width': 1.4 },
    })
    map.addLayer({
      id: ids.realLabel, source: 'openmaptiles', 'source-layer': 'poi', type: 'symbol', minzoom: DISCOVERY_MIN_ZOOM,
      filter: ['==', ['get', 'subclass'], 'parking'],
      layout: { 'text-field': 'P', 'text-font': ['Noto Sans Regular'], 'text-size': 11, 'text-allow-overlap': true, 'text-ignore-placement': true },
      paint: { 'text-color': '#eef0f2' },
    })
  }
  map.addSource('parque-demo-footprint', { type: 'geojson', data: DEMO_COVERAGE })
  map.addLayer({ id: ids.coverage, type: 'fill', source: 'parque-demo-footprint', paint: { 'fill-color': '#959ba4', 'fill-opacity': .20 } })
  map.addLayer({ id: ids.outline, type: 'line', source: 'parque-demo-footprint', paint: { 'line-color': '#bfc3c9', 'line-width': 1.8, 'line-dasharray': [2, 2] } })
  map.addSource('parque-demo-points', { type: 'geojson', data: toGeoJSON(DEMO_PARKING) })
  map.addLayer({ id: ids.demo, type: 'circle', source: 'parque-demo-points', paint: { 'circle-radius': 12, 'circle-color': '#464b51', 'circle-stroke-color': '#b4bac1', 'circle-stroke-width': 1.6 } })
  map.addLayer({ id: ids.availability, type: 'circle', source: 'parque-demo-points', paint: { 'circle-radius': 9, 'circle-color': ['match', ['get', 'status'], 'free', '#39cf98', 'occupied', '#f06c70', '#848991'], 'circle-stroke-color': '#1b2024', 'circle-stroke-width': 1 } })
  map.addLayer({ id: ids.demoLabel, type: 'symbol', source: 'parque-demo-points', layout: { 'text-field': 'P', 'text-font': ['Noto Sans Regular'], 'text-size': 10, 'text-allow-overlap': true, 'text-ignore-placement': true }, paint: { 'text-color': '#f8fafc', 'text-halo-color': '#1b2024', 'text-halo-width': 1 } })
  map.addSource('hdb', {type:'geojson',data:empty})
  map.addLayer({id:'hdb',source:'hdb',type:'circle',minzoom:11,paint:{
    'circle-radius':['interpolate',['linear'],['zoom'],11,3,15,14],
    'circle-color':['match',['get','status'],'free','#39cf98','occupied','#f06c70','#848991'],
    'circle-stroke-width':1,'circle-stroke-color':'#141618'}})
  map.addLayer({id:'counts',source:'hdb',type:'symbol',minzoom:15,layout:{
    'text-field':['get','display'],'text-font':['Noto Sans Regular'],'text-size':11},
    paint:{'text-color':'#121416'}})
  map.addSource('parque-selection', { type: 'geojson', data: empty })
  map.addLayer({ id: ids.selection, type: 'circle', source: 'parque-selection', paint: { 'circle-radius': 17, 'circle-color': 'transparent', 'circle-stroke-width': 2, 'circle-stroke-color': '#f2f4f5' } })
}

function syncStations(map:MapLibreMap,props:Props){
  const data=toGeoJSON(props.stations)
  data.features.forEach((f,i)=>{
    const p=props.stations[i]
    f.properties!.display=p.status==='unknown'?'?':String(p.counts?.available)
  })
  ;(map.getSource('hdb') as GeoJSONSource).setData(data)
}
function updateLayers(map: MapLibreMap, props: Props) {
  const { mode, layers, selected } = props
  const visibility = (id: string, visible: boolean) => { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none') }
  visibility('hdb',props.sg && (layers.discovery || layers.availability))
  visibility('counts',props.sg && layers.availability)
  visibility(ids.real, !props.sg && mode === 'real' && layers.discovery)
  visibility(ids.realLabel, !props.sg && mode === 'real' && layers.discovery)
  visibility(ids.demo, mode === 'demo' && layers.discovery)
  visibility(ids.demoLabel, mode === 'demo' && (layers.discovery || layers.availability))
  visibility(ids.availability, mode === 'demo' && layers.availability)
  visibility(ids.coverage, mode === 'demo' && layers.coverage)
  visibility(ids.outline, mode === 'demo' && layers.coverage)
  const selectedVisible = selected && selected.mode === mode && (layers.discovery || ((mode === 'demo' || props.sg) && layers.availability))
  ;(map.getSource('parque-selection') as GeoJSONSource | undefined)?.setData(selectedVisible ? toGeoJSON([selected]) : empty)
}

export const MapView = forwardRef<MapHandle, Props>(function MapView(props, ref) {
  const element = useRef<HTMLDivElement>(null)
  const mapRef = useRef<MapLibreMap | null>(null)
  const latest = useRef(props)
  const locationMarker = useRef<maplibregl.Marker | null>(null)
  latest.current = props
  const readyRef = useRef(false)
  const initializedMode = useRef(props.mode)

  useImperativeHandle(ref, () => ({
    zoom: delta => { const map = mapRef.current; if (map) map.easeTo({ zoom: map.getZoom() + delta, duration: 250 }) },
    fly: (center, zoom) => { mapRef.current?.flyTo({ center, zoom: zoom ?? 17, duration: 850, essential: false }) },
    locate: center => {
      const map = mapRef.current
      if (!map) return
      locationMarker.current?.remove()
      const dot = document.createElement('div'); dot.className = 'location-dot'; dot.title = 'Your location'
      locationMarker.current = new maplibregl.Marker({ element: dot }).setLngLat(center).addTo(map)
      map.flyTo({ center, zoom: 16, duration: 900, essential: false })
    },
    reset: () => { const map = mapRef.current; if (!map) return; if (latest.current.mode === 'demo') fitDemo(map); else if(!latest.current.sg)fitCameras(map,750); else map.flyTo({center:SG,zoom:START_ZOOM,bearing:0,pitch:0,duration:850}) },
  }), [])

  useEffect(() => {
    if (!element.current) return
    let map: MapLibreMap
    let active = true
    let hadError = false
    try {
      const demo = latest.current.mode === 'demo'
      map = new maplibregl.Map({
        container: element.current,
        style: BASEMAP, center: latest.current.sg ? SG : demo ? DEMO_CENTER : [37.59,55.74], zoom: latest.current.sg ? START_ZOOM : demo ? 17 : 9,
        minZoom: 1, maxZoom: 20, pitch: 0, dragRotate: false, maxPitch: 0,
        attributionControl: false, renderWorldCopies: false,
      })
    } catch {
      latest.current.onState('unavailable')
      return
    }
    mapRef.current = map
    map.addControl(new maplibregl.AttributionControl({
      compact: false,

    }), 'bottom-right')

    const refreshVisible = () => {
      if (!active || !readyRef.current) return
      const p = latest.current
      if (p.sg) {
        p.onVisible(map.getZoom()>=11 && (p.layers.discovery || p.layers.availability) ?
          p.stations.filter(station=>map.getBounds().contains(station.coordinates))
            .sort((a,b)=>map.getCenter().distanceTo(maplibregl.LngLat.convert(a.coordinates))-map.getCenter().distanceTo(maplibregl.LngLat.convert(b.coordinates))) : [])
      } else if (p.mode === 'demo') {
        p.onVisible(p.layers.discovery || p.layers.availability ? DEMO_PARKING.filter(item => map.getBounds().contains(item.coordinates)) : [])
      } else if (p.layers.discovery && map.getLayer(ids.real) && map.getZoom() >= DISCOVERY_MIN_ZOOM) {
        const unique = new Map<string, Parking>()
        map.queryRenderedFeatures({ layers: [ids.real] }).forEach(feature => {
          if (feature.geometry.type !== 'Point') return
          const parking = fromTilePoint(feature.geometry.coordinates, feature.properties)
          if (parking && !unique.has(parking.id)) unique.set(parking.id, parking)
        })
        const center = map.getCenter()
        const distance = (item: Parking) => Math.hypot((item.coordinates[0] - center.lng) * Math.cos(center.lat * Math.PI / 180), item.coordinates[1] - center.lat)
        p.onVisible([...unique.values()].sort((a,b) => distance(a) - distance(b)))
      } else p.onVisible([])
    }
    const reportViewport = () => {
      const c = map.getCenter().wrap()
      const b=map.getBounds()
      latest.current.onViewport({ bounds:[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()], center: [c.lng, c.lat], zoom: map.getZoom() })
    }
    const handleClick = (event: MapMouseEvent) => {
      if (!readyRef.current) return
      const p = latest.current
      const potential = p.sg ? ['hdb'] : p.mode === 'real' ? (p.layers.discovery ? [ids.real] : []) :
        [...(p.layers.availability ? [ids.availability] : []), ...(p.layers.discovery ? [ids.demo] : [])]
      const visible = potential.filter(id => map.getLayer(id))
      if (!visible.length) return
      const hit = map.queryRenderedFeatures(event.point, { layers: visible })[0]
      if (!hit || hit.geometry.type !== 'Point') return
      const parking = p.sg ? p.stations.find(row=>row.id===hit.properties.id) : p.mode === 'demo' ? DEMO_PARKING.find(item => item.id === hit.properties.id) : fromTilePoint(hit.geometry.coordinates, hit.properties)
      if (parking) p.onSelect(parking)
    }
    const hover = (event: MapMouseEvent) => {
      const p = latest.current
      const visible = p.sg ? ['hdb'].filter(id=>map.getLayer(id)) : (p.mode === 'real' ? (p.layers.discovery ? [ids.real] : []) : [...(p.layers.discovery ? [ids.demo] : []), ...(p.layers.availability ? [ids.availability] : [])]).filter(id => map.getLayer(id))
      map.getCanvas().style.cursor = visible.length && map.queryRenderedFeatures(event.point, { layers: visible }).length ? 'pointer' : ''
    }
    const timeout = window.setTimeout(() => {
      if (active && !readyRef.current) latest.current.onState('unavailable')
    }, 18000)
    map.on('error', () => {
      if (!active) return
      hadError = true
      if (readyRef.current) latest.current.onState('degraded')
    })
    map.on('load', () => {
      if (!active) return
      try {
        tuneBasemap(map)
        addLayers(map)
        syncStations(map,latest.current)
        readyRef.current = true
        updateLayers(map, latest.current)
        latest.current.onState(hadError || !map.getLayer(ids.real) ? 'degraded' : 'ready')
        if (latest.current.mode === 'demo') fitDemo(map, 0)
        else if (!latest.current.sg) fitCameras(map)
        reportViewport()
        refreshVisible()
      } catch (error) {
        console.error('Could not initialize parking layers', error)
        latest.current.onState('unavailable')
      }
      window.clearTimeout(timeout)
    })
    map.on('idle', refreshVisible)
    map.on('moveend', reportViewport)
    map.on('click', handleClick)
    map.on('mousemove', hover)
    const observer = new ResizeObserver(() => map.resize())
    observer.observe(element.current)
    return () => {
      active = false; window.clearTimeout(timeout); observer.disconnect()
      readyRef.current = false
      locationMarker.current?.remove(); locationMarker.current = null
      map.remove(); mapRef.current = null
    }
  }, [])

  useEffect(() => {
    if (readyRef.current && mapRef.current) updateLayers(mapRef.current, props)
  }, [props.layers, props.mode, props.selected])

  useEffect(() => {
    if (initializedMode.current === props.mode) return
    initializedMode.current = props.mode
    if (props.mode === 'demo' && mapRef.current) fitDemo(mapRef.current)
    else if(mapRef.current&&!latest.current.sg)fitCameras(mapRef.current,800)
    else mapRef.current?.flyTo({center:SG,zoom:START_ZOOM,duration:800,essential:false})
  }, [props.mode])
  useEffect(()=>{
    if(readyRef.current && mapRef.current) syncStations(mapRef.current,props)
  },[props.stations])
  useEffect(()=>{
    const map=mapRef.current
    if(!map)return
    const remove=props.live.map(({profile,reading})=>{
      const area=profile.area
      const badge=document.createElement('button')
      badge.className=profile.boxes.length>10?'row-marker dense':'row-marker'
      badge.type='button'
      badge.setAttribute('aria-label',profile.name+' parking camera area · '+(reading?'Recent area estimate':'Availability unknown'))
      badge.dataset.cameraProfile=profile.id
      badge.addEventListener('click',e=>{
        e.stopPropagation()
        map.flyTo({center:area,zoom:14,duration:700})
      })
      const caption=document.createElement('strong')
      caption.textContent=profile.name
      caption.title='Approximate area'
      const text=document.createElement('div')
      text.className='row-count'
      text.textContent=reading?reading.states.filter(s=>s==='occupied').length+' of '+profile.boxes.length+' likely occupied':'Availability unknown'
      const dots=document.createElement('div')
      dots.className='row-dots'
      for(let i=0;i<profile.boxes.length;i++){
        const dot=document.createElement('i')
        dot.className='dot '+(reading?.states[i]??'unknown')
        dot.title='Position '+(i+1)+' · '+(reading?.states[i]??'unknown')
        dots.append(dot)
      }
      badge.append(caption,text,dots)
      if(reading){
        const stamp=document.createElement('small')
        stamp.textContent=new Date(reading.time).toLocaleTimeString('en-GB',{timeZone:'Europe/Moscow',hour:'2-digit',minute:'2-digit'})+' MSK · Area estimate'
        badge.append(stamp)
      }
      const marker=new maplibregl.Marker({element:badge,anchor:'center'}).setLngLat(area).addTo(map)
      const details=(profile.slots??[]).map(({point},i)=>{
        const el=document.createElement('div')
        const state=reading?.states[i]??'unknown'
        el.className='bay-status '+state
        el.textContent=String(i+1)
        el.title=profile.name+' · '+(i+1)+' · '+state
        return {el,marker:new maplibregl.Marker({element:el}).setLngLat(point).addTo(map)}
      })
      const scale=()=>{
        badge.classList.toggle('compact',map.getZoom()<11||map.getZoom()>15)
        badge.classList.toggle('overview-pin',map.getZoom()<11)
        for(const {el} of details)el.hidden=map.getZoom()<19
      }
      scale()
      map.on("zoom",scale)
      return ()=>{map.off("zoom",scale);marker.remove();details.forEach(d=>d.marker.remove())}
    })
    return ()=>remove.forEach(fn=>fn())
  },[props.live])
  const connectedProfileIds=props.live.map(row=>row.profile.id).sort().join(',')
  useEffect(()=>{
    const map=mapRef.current
    if(!map||props.sg||props.mode==='demo'||!props.layers.coverage)return
    const markers=publicViews.filter(view=>!connectedProfileIds.split(',').includes(view.relatedProfile??'invalid')).map(view=>{
      const link=document.createElement('a')
      link.className='public-view-marker'
      link.href=view.page
      link.target='_blank'
      link.rel='noopener noreferrer'
      link.setAttribute('aria-label',view.name+' public view (opens source; availability unknown)')
      link.title='Opens public viewing page · availability unknown'
      const name=document.createElement('strong')
      name.textContent=view.name+(view.additionalViews?.length?' · '+(view.additionalViews.length+1)+' views':'')+' ↗'
      const label=document.createElement('small')
      label.textContent=view.scene==='panorama'?'Panorama · no parking data':'Public view · Unknown'
      link.append(name,label)
      link.addEventListener('click',e=>e.stopPropagation())
      const marker=new maplibregl.Marker({element:link,anchor:'center'}).setLngLat(view.area).addTo(map)
      const scale=()=>{
        const compact=map.getZoom()<11
        link.classList.toggle('compact',compact||map.getZoom()>15)
        link.classList.toggle('overview-pin',compact)
        marker.setOffset([0,0])
      }
      scale()
      map.on('zoom',scale)
      return ()=>{map.off('zoom',scale);marker.remove()}
    })
    return ()=>markers.forEach(remove=>remove())
  },[props.sg,props.mode,props.layers.coverage,connectedProfileIds])
  return <div className="map-canvas"  ref={element} aria-label="Interactive global parking map" />
})
