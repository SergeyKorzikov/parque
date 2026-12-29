import {type Live,identify} from './useRow'
import {Camera,useCollector} from './registry'
import {profiles} from './views'
import {cameraRows,sourceStorageKey,savedSourceValues} from './cameraHome'
import {CameraFallback} from './CameraFallback'
import {publicViews} from './publicViews'
import {Moscow} from './Moscow'
import {useHdb} from './useHdb'
import {label} from './hdb'
import { useMemo as ReactMemo, useCallback, useEffect, useRef, useState } from 'react'
import { MapView, type Layers, type MapHandle, type MapState, type Viewport } from './MapView'
import { coordinatesText, DISCOVERY_MIN_ZOOM, formatObservationTime, observationLabel, START, START_ZOOM, type Mode, type Parking } from './domain'

const INITIAL_LAYERS: Layers = { discovery: true, availability: true, coverage: true }

function Icon({ kind }: { kind: 'pin' | 'layers' | 'target' | 'plus' | 'minus' | 'close' | 'arrow' | 'info' | 'reset' | 'map' | 'chevron' }) {
  const paths: Record<typeof kind, React.ReactNode> = {
    pin: <><path d="M20 10c0 5-8 10-8 10S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></>,
    layers: <><path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/></>,
    target: <><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></>,
    plus: <path d="M12 5v14M5 12h14"/>, minus: <path d="M5 12h14"/>,
    close: <path d="m6 6 12 12M6 18 18 6"/>,
    arrow: <path d="M8 16 16 8M8 8h8v8"/>,
    info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/></>,
    reset: <><path d="M3 12a9 9 0 1 1 3 6.7M3 12V5m0 7h7"/></>,
    map: <><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6Zm6-3v15m6-12v15"/></>,
    chevron: <path d="m9 6 6 6-6 6"/>,
  }
  return <svg aria-hidden="true" className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">{paths[kind]}</svg>
}

function LayerToggle({ label, description, enabled, onChange }: { label: string; description: string; enabled: boolean; onChange: () => void }) {
  return <label className="layer-toggle">
    <span><strong>{label}</strong><small>{description}</small></span>
    <input type="checkbox" checked={enabled} onChange={onChange} />
    <span className="switch" aria-hidden="true" />
  </label>
}

function Detail({ parking, close }: { parking: Parking; close: () => void }) {
  const demo = parking.mode === 'demo'
  return <section className="detail" aria-label="Selected parking details">
    <div className="detail-top"><span className="eyebrow">{demo ? 'SIMULATED SPACE' : 'MAPPED FACILITY'}</span><button className="icon-button small" onClick={close} aria-label="Close parking details"><Icon kind="close"/></button></div>
    <h2>{parking.name}</h2>
    <p className={`status-text ${parking.status}`}><span className={`dot ${parking.status}`}/>{parking.counts?label(parking):observationLabel(parking)}{demo && parking.status !== 'unknown' ? ' · simulated' : ''}</p>
    <dl>
      <div><dt>Source</dt><dd>{parking.source}</dd></div>
      {(parking.counts || demo) && <div><dt>{parking.counts?'HDB update':'Observation'}</dt><dd>{formatObservationTime(parking.counts?new Date(parking.counts.time).toISOString():parking.observedAt)}</dd></div>}
      <div><dt>Coordinates</dt><dd>{coordinatesText(parking.coordinates)}</dd></div>

    </dl>
    <p className="note">{parking.counts?'Reported car spaces for this facility. No individual bay is identified.':demo ? 'Simulated space. Do not use for navigation.' : 'Check local signs for access and prices.'}</p>
    {parking.sourceUrl && <a className="source-link" href={parking.sourceUrl} target="_blank" rel="noreferrer">View original map <Icon kind="arrow"/></a>}
  </section>
}

export function App() {
  const [singapore,setSingapore]=useState(()=>location.hash==='#singapore')
  const [mode, setMode] = useState<Mode>(location.hash==="#demo"?"demo":"real")
  const [layers, setLayers] = useState<Layers>(INITIAL_LAYERS)
  const [selected, setSelected] = useState<Parking | null>(null)
  const [visible, setVisible] = useState<Parking[]>([])
  const [viewport, setViewport] = useState<Viewport>({ center: START, zoom: START_ZOOM })
  const [mapState, setMapState] = useState<MapState>('loading')
  const [retry, setRetry] = useState(0)
  const [geoMessage, setGeoMessage] = useState('')
  const [locating, setLocating] = useState(false)
  const [discovery,setDiscovery]=useState<number|null>(()=>location.hash==="#parking"?0:location.hash==="#satellite"?1:location.hash==="#operators"?2:null)
  const [about, setAbout] = useState(false)
  const [sheetExpanded, setSheetExpanded] = useState(false)
  const map = useRef<MapHandle>(null)
  const panel = useRef<HTMLElement>(null)
  const demo = mode === 'demo'
  const sg=singapore && !demo
  const [sources,setSources]=useState<Record<string,string>>({})
  const [connect,setConnect]=useState(false)
  const [error,setError]=useState(false)
  const [local,setLocal]=useState(location.hostname==='127.0.0.1'&&location.hash==='#local')
  const [results,setResults]=useState<Record<string,Live>>({})
  const send=useCallback((row:Live)=>setResults(old=>({...old,[row.profile.id]:row})),[])
  const remote=useCollector(local&&!demo&&!sg)
  const live=ReactMemo(()=>cameraRows(!demo&&!sg,sources,results,local,remote,viewport.bounds),[local,remote,results,sources,viewport,demo,sg])
  const connectedCount=local?Object.keys(remote).length:Object.keys(sources).length
  const connected=!demo&&!sg&&connectedCount>0
  const active=live.filter(r=>!local&&sources[r.profile.id]&&r.status!=='Outside map view')
  const [sourcesReady,setSourcesReady]=useState(false)
  useEffect(()=>{
    let active=true
    const args=new URLSearchParams(location.hash.slice(1))
    const fragment=args.getAll('camera').slice(0,profiles.length)
    let remembered:string[]=[]
    try{remembered=savedSourceValues(sessionStorage.getItem(sourceStorageKey))}catch{/* storage unavailable */}
    const inputs=fragment.length?fragment:remembered
    void Promise.all(inputs.map(async url=>{
      try{const p=await identify(url);return p?[p.id,url]:null}catch{return null}
    })).then(values=>{
      if(!active)return
      setSources(Object.fromEntries(values.filter(v=>v!==null)))
      if(fragment.length&&values.includes(null)){setError(true);setConnect(true)}
      setSourcesReady(true)
    })
    return ()=>{active=false}
  },[])
  useEffect(()=>{
    if(!sourcesReady)return
    try{sessionStorage.setItem(sourceStorageKey,JSON.stringify(Object.values(sources)))}catch{/* storage unavailable */}
  },[sources,sourcesReady])
  useEffect(()=>{
    if(!connected&&Object.keys(results).length)setResults({})
  },[connected,results])
  function disconnect(){
    setLocal(false)
    setResults({})
    setSources({})
    setConnect(false)
    setError(false)
    try{sessionStorage.removeItem(sourceStorageKey)}catch{/* storage unavailable */}
    history.replaceState(null,'','#moscow')
  }
  const {rows,message}=useHdb(sg)
  const stations=ReactMemo(()=>layers.availability?rows:rows.map(p=>({...p,status:'unknown' as const,counts:undefined})),[rows,layers.availability])
  const current=sg?stations.find(p=>p.id===selected?.id):selected
  function city(next:boolean){
    setGeoMessage('')
    setResults({})
    setConnect(false)
    setError(false)
    setSingapore(next)
    history.replaceState(null,'',next?'#singapore':'#moscow')
    setMode('real')
    setSelected(null)
    setLayers(INITIAL_LAYERS)
    setVisible([])
    setSheetExpanded(false)
    setRetry(r=>r+1)
    setMapState('loading')
    if(panel.current) panel.current.scrollTop=0
  }
  useEffect(() => {
    if (["#cameras", "#vision"].includes(location.hash)) history.replaceState(null, "", "#moscow")
  }, [])
  useEffect(() => {
    if (!about) return
    const handle = (event: KeyboardEvent) => { if (event.key === 'Escape') {setAbout(false)} }
    window.addEventListener('keydown', handle)
    return () => window.removeEventListener('keydown', handle)
  }, [about])

  const choose = useCallback((parking: Parking | null) => {
    setSelected(parking)
    if (parking) {
      setSheetExpanded(true)
      if (panel.current) panel.current.scrollTop = 0
    }
  }, [])
  const toggleLayer = (layer: keyof Layers) => {
    setLayers(old => ({ ...old, [layer]: !old[layer] }))
    if (layer !== 'coverage') setSelected(null)
  }
  const locate = () => {
    if (!navigator.geolocation) { setGeoMessage('Location is not supported on this device.'); return }
    setLocating(true); setGeoMessage('Requesting your location…')
    navigator.geolocation.getCurrentPosition(
      pos => { map.current?.locate([pos.coords.longitude, pos.coords.latitude]); setLocating(false); setGeoMessage('Location shown on the map.'); },
      err => { setLocating(false); setGeoMessage(err.code === 1 ? 'Location permission denied.' : 'Could not determine your location. Try again.'); },
      { enableHighAccuracy: false, timeout: 12000, maximumAge: 60000 },
    )
  }
  const pickFromList = (parking: Parking) => { choose(parking); map.current?.fly(parking.coordinates, Math.max(viewport.zoom, 17)) }
  const count = visible.filter(p => p.mode === mode).length
  const listed = visible.filter(p => p.mode === mode)
  const sourceAvailable = mapState === 'ready' || mapState === 'degraded'
  const fallback=!demo&&!sg&&!sourceAvailable

  return <main className="app-shell">
    {active.map(({profile})=>
      <Camera key={profile.id} source={sources[profile.id]} profile={profile} send={send}/>)}
    <header className="topbar">
      <a className="wordmark" href="./" aria-label="parque home">parque<span>.</span></a>
      <div className="header-caption"><span className="header-divider"/>Parking map</div>
      <div className="header-right"><button className="about-button" aria-label="About parque" onClick={() => setAbout(true)}><Icon kind="info"/><span>About</span></button></div>
    </header>

    <section className="workspace">
      <aside ref={panel} className={`sidebar ${sheetExpanded ? 'expanded' : ''}`} aria-label="Parking controls and results">
        <button className="sheet-handle" aria-expanded={sheetExpanded} onClick={() => setSheetExpanded(!sheetExpanded)}><span/><span className="sr-only">{sheetExpanded ? 'Collapse parking panel' : 'Expand parking panel'}</span></button>
        <div className="side-content">
          <div className="section-heading"><div><h1>Find parking</h1></div><span className="heading-icon"><Icon kind="map"/></span></div>
          <div className="mode-switch" aria-label="Data mode">
            <button aria-pressed={!demo&&!sg} className={!demo&&!sg ? 'active' : ''} onClick={() => city(false)}>Moscow</button>
            <button aria-pressed={sg} className={sg?'active':''} onClick={()=>city(true)}>Singapore</button>
          </div>
          <p className="mode-copy"> {sg ? 'HDB car parks · '+message+'. Checks every minute while visible. Grey means no recent count.' : demo ? 'Synthetic observations in an illustrative area. Nothing here reflects actual availability.' : connected ? 'Camera estimates by area. Red indicates a likely vehicle; grey means unknown.' : 'Camera areas are shown by default. Connect a permitted feed for current estimates. Grey means unknown.'}</p>
          {!sg&&!demo&&<div className="street">
            <h2 className="camera-heading">{profiles.length} parking camera areas</h2>
            <p>{connectedCount} connected {!fallback&&<>· <button type="button" className="street-link" onClick={()=>map.current?.reset()}>Show all on map</button></>}</p>
            {live.map(({profile,reading,status})=><section key={profile.id} aria-label={profile.name}>
              <button className="street-link" onClick={()=>map.current?.fly(profile.area,14)}>{profile.name} ↗</button> <a className="camera-source-link" href={profile.page} target="_blank" rel="noreferrer">Public page ↗</a>
              <div aria-live="polite">{reading?
                <>{reading.states.filter(s=>s==='occupied').length} of {profile.boxes.length} positions appear occupied · {new Date(reading.time).toLocaleTimeString('en-GB',{timeZone:'Europe/Moscow',hour:'2-digit',minute:'2-digit'})} MSK</>:status+' · Availability unknown'}</div>
            </section>)}
            {connected&&<>
              <p>Approximate areas · Vehicles may be outside marked bays. Updates about once a minute while visible.</p>
              <button className="street-link" onClick={disconnect}>Disconnect {connectedCount>1?'cameras':'camera'}</button>
            </>}
            {local&&!connected&&<p>Waiting for local camera data…</p>}
            {!local&&connectedCount<profiles.length&&(connect?<form onSubmit={async e=>{
              e.preventDefault()
              const value=String(new FormData(e.currentTarget).get('url')).trim()
              const profile=await identify(value)
              if(profile){setSources(old=>({...old,[profile.id]:value}));setConnect(false);setError(false)}
              else setError(true)
            }}>
              <label>Metropolia · Salaryevo Park · Green Park · City Bay<input className="dest" name="url" type="url" placeholder="https://…/playlist.m3u8" required/></label>
              <p>Use a permitted stream. Your browser processes video on this device. Approved links are remembered only in this browser tab until disconnected.</p>
              {error&&<p role="alert">This view has no matching parking layout.</p>}
              <button className="street-link">Connect</button> <button type="button" className="street-link" onClick={()=>{setConnect(false);setError(false)}}>Cancel</button>
            </form>:<button className="street-link" onClick={()=>setConnect(true)}>Connect a parking camera</button>)}
          </div>}
          {!demo&&!sg&&<button className="dest" onClick={()=>setDiscovery(0)}>Park &amp; Ride · Operator data · Satellite</button>}
          {!demo&&!sg&&<select aria-label="Moscow destinations" className="dest" value="" onChange={e=>{
            const [lng,lat]=e.target.value.split(',').map(Number)
            choose(null);map.current?.fly([lng,lat],16)
          }}><option value="" disabled>Explore Moscow near…</option><option value="37.6186,55.7601">Bolshoi Theatre</option><option value="37.6012,55.7314">Gorky Park area</option><option value="37.539,55.749">Moscow City</option><option value="37.6328,55.821">VDNKh · Main entrance</option><option value="37.6063,55.7525">Arbatskaya</option></select>}
          {current && current.mode === mode && <Detail parking={current} close={() => choose(null)}/>}
          <div className="section-heading subheading"><h2><Icon kind="layers"/> Map layers</h2></div>
          <div className="layer-list">
            <LayerToggle label="Parking map" description={sg?'HDB facilities':demo ? 'Simulated spaces' : 'Parking locations'} enabled={layers.discovery} onChange={() => toggleLayer('discovery')}/>
            {(sg || demo) && <LayerToggle label="Parking availability" description={sg?'Reported counts · cars only':demo ? 'Simulated last-known states' : 'No verified observations'} enabled={layers.availability} onChange={() => toggleLayer('availability')}/>}
            {!sg && <LayerToggle label={demo?"Observation coverage":"Public camera views"} description={demo?"Illustrative footprint":"Public viewing areas · availability unknown"} enabled={layers.coverage} onChange={() => toggleLayer('coverage')}/>}
          </div>
          {!sg&&!demo&&layers.coverage&&<section className="coverage-card" aria-label="Public camera views">
            <div className="coverage-heading">Public camera views</div>
            {publicViews.map(view=><div className="public-view-row" key={view.id}>
              <button className="street-link" onClick={()=>map.current?.fly(view.area,14)}>{view.name}</button>
              <a href={view.page} target="_blank" rel="noopener noreferrer">Open view ↗</a>
              <small>{view.scene==='panorama'?'Panorama · no parking data':'Availability unknown'} · checked {view.checked}</small>
              {view.additionalViews?.map(extra=><a key={extra.page} className="additional-view-link" href={extra.page} target="_blank" rel="noopener noreferrer">{extra.name} ↗ · checked {extra.checked}</a>)}
            </div>)}
          </section>}
          {demo && <section className="coverage-card">
            <div className="coverage-heading"><span className="coverage-symbol"><span/></span><span>Simulated area</span></div>
            <p>All spaces in this area are fictional.</p>
          </section>}
          <div className="section-heading subheading result-heading"><h2>{demo ? 'Simulated spaces' : 'Mapped facilities'}</h2><span className="count">{sourceAvailable ? count : '—'} in view</span></div>
          <div className="results">
            {!sourceAvailable ? <p className="empty-state">{mapState === 'unavailable' ? 'Map unavailable. Retry to load parking data.' : 'Loading map data…'}</p> :
              !(layers.discovery || ((demo || sg) && layers.availability)) ? <p className="empty-state">Turn on the relevant map layer to see results.</p> :
              !demo && viewport.zoom < (sg?11:DISCOVERY_MIN_ZOOM) ? <p className="empty-state">Zoom in to street level to see mapped facilities.</p> :
              count === 0 ? <p className="empty-state">No {demo ? 'sample spaces' : 'mapped parking facilities'} visible in this view. {demo ? 'Return to the demo area or pan the map.' : 'This does not mean there is no parking.'}</p> :
              listed.map(p => <button key={p.id} className={`result-row ${selected?.id === p.id ? 'selected' : ''}`} onClick={() => pickFromList(p)}>
                <span className={`parking-icon ${p.status}`}>P</span><span className="result-text"><strong>{p.name}</strong><small>{demo ? observationLabel(p) : sg?label(p):coordinatesText(p.coordinates)}</small></span><Icon kind="chevron"/>
              </button>)}
          </div>
          <footer className="panel-footer">Data source: {sg?'HDB · data.gov.sg':demo ? 'Synthetic scenario' : 'OpenStreetMap'}<br/>Use only when safely parked.</footer>
        </div>
      </aside>

      <section className={(!sg&&!demo)?"map-area with-rows":"map-area"} aria-label="Parking map">
        <MapView live={live} key={retry+mode} sg={sg} stations={stations} ref={map} mode={mode} layers={layers} selected={current??null} onSelect={choose} onVisible={setVisible} onViewport={setViewport} onState={setMapState}/>
        {fallback&&<CameraFallback live={live} showPublic={layers.coverage} loading={mapState==='loading'}/>}
        {!fallback&&<div className="map-topline">
          <div className="map-chip"><span className="dot unknown"/>{sg?'SINGAPORE · HDB':demo ? 'DEMO · SYNTHETIC DATA' : 'MOSCOW · CAMERA AREAS'}</div>
          <div className="map-location"><Icon kind="pin"/><span>{coordinatesText(viewport.center)}</span></div>
        </div>}
        {!fallback&&<div className="map-controls">
          <button aria-label="Use my location" title="Use my location" onClick={locate} disabled={locating}><Icon kind="target"/></button>
          <div className="zoom-group"><button title="Zoom in" aria-label="Zoom in" onClick={() => map.current?.zoom(1)}><Icon kind="plus"/></button><button title="Zoom out" aria-label="Zoom out" onClick={() => map.current?.zoom(-1)}><Icon kind="minus"/></button></div>
          <button title={demo ? 'Return to demo area' : 'Reset map view'} aria-label={demo ? 'Return to demo area' : 'Reset map view'} onClick={() => map.current?.reset()}><Icon kind="reset"/></button>
        </div>}
        {geoMessage && <div className="geo-message" role="status">{geoMessage}<button aria-label="Dismiss location message" onClick={() => setGeoMessage('')}><Icon kind="close"/></button></div>}
        {mapState === 'loading' && !fallback && <div className="map-notice" role="status"><span className="spinner"/> Loading the map…</div>}
        {mapState === 'unavailable' && fallback && <button className="fallback-retry" onClick={()=>{setMapState('loading');setRetry(r=>r+1)}}>Retry street map</button>}
        {mapState === 'unavailable' && !fallback && <div className="map-notice error"><div><strong>Map not available</strong><p>Check your connection and try again.</p></div><button onClick={() => { setMapState('loading'); setVisible([]); setSelected(null); setRetry(r => r+1) }}>Retry</button></div>}
        {mapState === 'degraded' && <div className="map-warning" role="status">Some map content could not load. <button onClick={() => { setMapState('loading'); setVisible([]); setSelected(null); setRetry(r => r+1) }}>Retry</button></div>}
        {!fallback&&<div className="legend">
          <p className="legend-title">{sg?'HDB · reported car spaces':demo ? 'Simulated last-known state' : 'Parking map legend'}</p>
           {sg ? <div className="legend-items">{layers.availability&&<><span><i className="dot free"/>Spaces</span><span><i className="dot occupied"/>Full</span></>}<span><i className="dot unknown"/>Unknown</span></div>:demo ? <div className="legend-items"><span><i className="dot free"/>Was free</span><span><i className="dot occupied"/>Was occupied</span><span><i className="dot unknown"/>Unknown</span><span><i className="outline-dot"/>Demo coverage</span></div> : <div className="legend-items"><span><i className="mini-p">P</i>Mapped parking</span><span><i className="dot unknown"/>No availability data</span></div>}
          {demo && <button className="demo-return" onClick={() => map.current?.reset()}>Return to sample area <Icon kind="arrow"/></button>}
        </div>}
      </section>
    </section>
    {discovery!==null && <Moscow initial={discovery} close={()=>{setDiscovery(null);if(!connected)history.replaceState(null,"","#moscow")}}/>}
    {about && <div className="dialog-backdrop" onClick={() => setAbout(false)}><section className="about-dialog" role="dialog" aria-modal="true" aria-labelledby="about-title" onClick={e => e.stopPropagation()}>
      <div className="detail-top"><span className="wordmark">parque.</span><button className="icon-button" aria-label="Close about" onClick={() => setAbout(false)}><Icon kind="close"/></button></div>
      <h2 id="about-title">About parque</h2><p>Version 0.6.8 — parking map. Parking map is independent of availability observations.</p>
      <p>Singapore · Housing &amp; Development Board via data.gov.sg · <a href="https://data.gov.sg/datasets/d_23f946fa557947f93a8043bbef41dd09/view">Carpark Information</a> · <a href="https://data.gov.sg/datasets/d_ca933a644e55d34fe21f28b8052fac63/view">Availability</a> · <a href="https://data.gov.sg/open-data-licence">Open Data Licence</a></p>
      <p>Location is requested only on demand and is not stored by parque. Map tiles are provided by OpenFreeMap; map requests go to that provider. Online connection required.</p>
      <p><a href="https://openfreemap.org/" target="_blank" rel="noreferrer">OpenFreeMap</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors / ODbL</a></p>
      <button className="dialog-button" onClick={() => setAbout(false)}>Close</button>
    </section></div>}
  </main>
}
