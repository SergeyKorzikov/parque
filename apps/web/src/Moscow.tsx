import { useEffect, useRef, useState } from 'react'
import { zones } from './parkRide'

const tabs = ['Park & Ride', 'Satellite', 'Operator data']
const normalize = (value: string) => value.toLowerCase().replaceAll('ё','е').trim()
const imagery = 'https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=VIIRS_NOAA20_CorrectedReflectance_TrueColor&STYLES=&FORMAT=image/jpeg&SRS=EPSG:4326&BBOX=36.7,55.1,38.1,56.1&WIDTH=512&HEIGHT=640&TIME='

export function Moscow({close, initial}:{close:()=>void; initial:number}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [tab,setTab] = useState(initial)
  const [query,setQuery] = useState('')
  const [sat,setSat] = useState({date:'',src:'',failed:false})
  useEffect(()=>{
    if(tab!==1)return
    let stopped=false
    let image=''
    const controller=new AbortController()
    async function load(){
      for(let i=0;i<3&&!stopped;i++){
        const date=new Date(Date.now()-i*86400000).toISOString().slice(0,10)
        try{
          const res=await fetch(imagery+date,{signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])})
          if(!res.ok)continue
          const blob=await res.blob()
          const bitmap=await createImageBitmap(blob)
          const canvas=document.createElement('canvas')
          canvas.width=canvas.height=24
          const ctx=canvas.getContext('2d')!
          ctx.drawImage(bitmap,0,0,24,24)
          bitmap.close()
          const red=ctx.getImageData(0,0,24,24).data.filter((_,k)=>k%4===0)
          if(Math.max(...red)-Math.min(...red)<6||red.filter(v=>v>5).length<300)continue
          if(stopped)return
          URL.revokeObjectURL(image)
          image=URL.createObjectURL(blob)
          setSat({date,src:image,failed:false})
          return
        }catch{continue}
      }
      if(!stopped)setSat({date:'',src:'',failed:true})
    }
    setSat({date:'',src:'',failed:false})
    void load()
    const timer=window.setInterval(load,3600000)
    return ()=>{stopped=true;controller.abort();clearInterval(timer);URL.revokeObjectURL(image)}
  },[tab])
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
    {tab===2 && <>
      <a className="mos-row" href="https://parking.mos.ru/" target="_blank" rel="noreferrer">
        <b>Moscow Parking ↗</b><span>Official city parking directory. Availability is shown by the operator where supported.</span>
      </a>
      <a className="mos-row" href="https://parking.svo.su/" target="_blank" rel="noreferrer">
        <b>Sheremetyevo Parking ↗</b><span>Moscow region · The airport operator publishes live free-space counts.</span>
      </a>
      <a className="mos-row" href="https://parking.svo.su/en/occupiedplaces" target="_blank" rel="noreferrer">
        <b>Sheremetyevo parking map ↗</b><span>Official space availability diagram.</span>
      </a>
      <a className="mos-row" href="https://a1park.com/" target="_blank" rel="noreferrer">
        <b>A1 PARK ↗</b><span>Commercial parking booking inventory, not measured street occupancy.</span>
      </a>
    </>}
    {tab===1 && <>
      <h3>Moscow region {sat.date&&"· "+sat.date+" UTC"}</h3>
      <p>NASA GIBS · NOAA-20 / VIIRS · True color. Regional view only. Parking availability is unknown.</p>
      {sat.src && <img src={sat.src} alt="Satellite view of the Moscow region" referrerPolicy="no-referrer" onError={()=>setSat({...sat,src:"",failed:true})}/>}
      {!sat.src&&!sat.failed&&<p>Loading satellite image…</p>}
      {sat.failed && <p>Image unavailable.</p>}
      <a href={"https://worldview.earthdata.nasa.gov/?v=36.7,55.1,38.1,56.1&t="+sat.date+"&l=VIIRS_NOAA20_CorrectedReflectance_TrueColor"} target="_blank" rel="noreferrer">Explore dates in NASA Worldview ↗</a>
    </>}
  </dialog>
}
