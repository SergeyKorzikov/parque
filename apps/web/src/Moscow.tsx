import { useEffect, useRef, useState } from 'react'
import { zones } from './parkRide'

const tabs = ['Park & Ride', 'Cameras', 'Satellite']
const normalize = (value: string) => value.toLowerCase().replaceAll('ё','е').trim()
const imagery = 'https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&STYLES=&FORMAT=image/jpeg&SRS=EPSG:4326&BBOX=36.7,55.1,38.1,56.1&WIDTH=512&HEIGHT=640&TIME=2026-06-01'

export function Moscow({close, initial}:{close:()=>void; initial:number}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [tab,setTab] = useState(initial)
  const [query,setQuery] = useState('')
  const [failed,setFailed] = useState(false)
  const matches = zones.filter(([id,district,address]) =>
    normalize([id,district,address].join(' ')).includes(normalize(query)))
  useEffect(()=>{
    const el = dialog.current!
    el.showModal()
    return ()=>el.close()
  },[])
  return <dialog className="mos" ref={dialog} aria-label="Moscow discovery" onCancel={close}>
    <div className="detail-top"><strong>Moscow discovery</strong><button className="icon-button" aria-label="Close discovery" onClick={close}>✕</button></div>
    <div className="mode-switch">{tabs.map((name,i)=>
      <button key={name} aria-pressed={tab===i} className={tab===i?'active':''} onClick={()=>setTab(i)}>{name}</button>)}</div>
    {tab===0 && <>
      <p>City directory · 24 Dec 2026 · Availability unknown</p>
      <input type="search" className="dest" aria-label="Search parking directory" placeholder="Zone, district or street · 9097, САО…" value={query} onChange={e=>setQuery(e.target.value)}/>
      <div aria-live="polite">{matches.length} of {zones.length} entries · <a href="https://transport.mos.ru/parking/aboutparking/perehvaty" target="_blank" rel="noreferrer">Moscow Transport</a></div>
      <p>Original place names. Open a map search to check the location.</p>
      {matches.map(([id,district,address,street],i)=><a className="mos-row" key={i} href={'https://www.openstreetmap.org/search?query='+encodeURIComponent('Москва, '+address)} target="_blank" rel="noreferrer">
        <b>{id} · {district} {street?'· On-street':''} ↗</b><span lang="ru">{address}</span>
      </a>)}
    </>}
    {tab===1 && <>
      <h3>37 frames decoded</h3>
      <p>24 Dec 2026 · 51 video URLs tested. Streams can share a view. These are research results, with no live parking coverage.</p>
      <p>Two frames from Salaryevo Park showed a row of vehicles. The camera clock advanced from 14:39:56 to 14:40:50.</p>
      <h3>Four views · 36 manual crops</h3>
      <p>How often each model reported occupied on 28 vehicle crops and 8 road controls. A road patch cannot establish that a bay is free.</p>
      <table><thead><tr><th>Model</th><th>Vehicle</th><th>Road</th></tr></thead>
      <tbody><tr><td>ExtraTrees</td><td>28 / 28</td><td>1 / 8</td></tr>
      <tr><td>MobileNetV3 S</td><td>25 / 28</td><td>3 / 8</td></tr>
      <tr><td>ResNet18</td><td>24 / 28</td><td>1 / 8</td></tr></tbody></table>
      <p>ResNet18 labelled two vehicle crops free. No empty bays were verified. No camera imagery is republished.</p>
      <a href="https://camrealtime.ru/moskva/" target="_blank" rel="noreferrer">Camera directory ↗</a>
    </>}
    {tab===2 && <>
      <h3>Moscow region · 1 Jun 2026</h3>
      <p>NASA GIBS · Terra / MODIS · True color archive. Cloud cover and image resolution prevent individual vehicle counts.</p>
      {!failed && <img src={imagery} alt="Archived satellite view of the Moscow region" referrerPolicy="no-referrer" onError={()=>setFailed(true)}/>}
      {failed && <p>Image unavailable.</p>}
      <a href="https://worldview.earthdata.nasa.gov/?v=36.7,55.1,38.1,56.1&t=2026-06-01&l=MODIS_Terra_CorrectedReflectance_TrueColor" target="_blank" rel="noreferrer">Explore dates in NASA Worldview ↗</a>
    </>}
  </dialog>
}
