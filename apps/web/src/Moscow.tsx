import { useEffect, useRef, useState } from 'react'
import { zones } from './parkRide'

const tabs = ['Park & Ride', 'Satellite']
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
  return <dialog className="mos" ref={dialog} aria-label="Moscow parking" onCancel={close}>
    <div className="detail-top"><strong>Moscow parking</strong><button className="icon-button" aria-label="Close discovery" onClick={close}>✕</button></div>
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
      <h3>Moscow region · 1 Jun 2026</h3>
      <p>NASA GIBS · Terra / MODIS · True color archive. Regional view only. Parking availability is unknown.</p>
      {!failed && <img src={imagery} alt="Archived satellite view of the Moscow region" referrerPolicy="no-referrer" onError={()=>setFailed(true)}/>}
      {failed && <p>Image unavailable.</p>}
      <a href="https://worldview.earthdata.nasa.gov/?v=36.7,55.1,38.1,56.1&t=2026-06-01&l=MODIS_Terra_CorrectedReflectance_TrueColor" target="_blank" rel="noreferrer">Explore dates in NASA Worldview ↗</a>
    </>}
  </dialog>
}
