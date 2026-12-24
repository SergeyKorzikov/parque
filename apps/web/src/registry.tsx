import {useEffect,useState} from 'react'
import {profiles,type Profile} from './views'
import {useRow,identify,type Live} from './useRow'
import {fresh} from './row'

type Sink=(row:Live)=>void
export function Camera({source,profile,send}:{source:string;profile:Profile;send:Sink}){
  const {reading,status}=useRow(source,profile)
  useEffect(()=>send({profile,reading,status}),[profile,reading,status,send])
  return null
}

type Host=Window & {report:(id:string,reading:Live['reading'])=>Promise<void>; feeds:string[]}
function publish({profile,reading}:Live){
  void (window as unknown as Host).report(profile.id,reading)
}
export function Processor(){
  const [sources,set]=useState<Record<string,string>>({})
  useEffect(()=>{
    const urls=(window as unknown as Host).feeds||[]
    void Promise.all(urls.map(async url=>[(await identify(url))?.id,url])).then(pairs=>
      set(Object.fromEntries(pairs.filter(([id])=>id))))
  },[])
  return <>{profiles.filter(p=>sources[p.id]).map(p=>
    <Camera key={p.id} profile={p} source={sources[p.id]} send={publish}/>)}</>
}

export function useCollector(enabled:boolean){
  const [data,set]=useState<Record<string,Live>>({})
  useEffect(()=>{
    if(!enabled)return
    let stopped=false,timer=0
    async function poll(){
      const next:Record<string,Live>={}
      try{
        const response=await fetch('./observations.json',{cache:'no-store',signal:AbortSignal.timeout(4000)})
        if(!response.ok)throw Error()
        const rows=await response.json()
        for(const profile of profiles){
          if(!Object.hasOwn(rows,profile.id))continue
          const r=rows[profile.id]
          const valid=r&&fresh(r.time,Date.now())&&Array.isArray(r.states)&&r.states.length===profile.boxes.length&&
            r.states.every((s:unknown,i:number)=>s==='occupied'||s==='unknown'||(s==='free'&&profile.slots?.[i]?.designated))
          next[profile.id]={profile,reading:valid?r:null,status:'Awaiting recent data'}
        }
      }catch{ /* A failed request must clear old results. */ }
      if(!stopped){set(next);timer=window.setTimeout(poll,5000)}
    }
    void poll()
    const expiry=setInterval(()=>set(old=>{
      const expired=Object.values(old).filter(v=>v.reading&&!fresh(v.reading.time,Date.now()))
      if(!expired.length)return old
      const next={...old}
      for(const v of expired)next[v.profile.id]={...v,reading:null}
      return next
    }),500)
    return ()=>{stopped=true;clearTimeout(timer);clearInterval(expiry)}
  },[enabled])
  return data
}
