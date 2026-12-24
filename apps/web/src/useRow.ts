import {useEffect,useState} from 'react'
import {agree,fresh} from './row'
export const area:[number,number]=[37.417,55.612]
const fingerprint='5a5e66f0a7b1aed06081fa2442215d3f24fac05ced3f740932597c1dce3fa57a'
export async function matchesCamera(source:string){
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(source))
  return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')===fingerprint
}
export type Reading={time:number;hits:boolean[]}
export function useRow(source:string) {
  const [reading,setReading]=useState<Reading|null>(null)
  const [status,setStatus]=useState('Checking camera…')
  useEffect(()=>{
    setReading(null)
    if(!source)return
    let stopped=false, cycle=0, next=0, expiry=0
    let cancel=()=>{}
    function clear(){
      ++cycle; cancel(); clearTimeout(next);clearTimeout(expiry)
      setReading(null)
    }
    async function sample(){
      if(stopped||document.hidden)return
      const id=++cycle
      setStatus('Checking camera…')
      try{
        if(!await matchesCamera(source)){
          if(id===cycle)setStatus('Camera layout unavailable')
          return
        }
        const {default:Hls}=await import('hls.js')
        if(id!==cycle)return
        if(!Hls.isSupported() || !('OffscreenCanvas' in window) || !('createImageBitmap' in window)){setStatus('Video unavailable in this browser');return}
        const worker=new Worker(new URL('./row.worker.ts',import.meta.url),{type:'module'})
        const v=document.createElement('video')
        v.muted=true;v.playsInline=true;v.autoplay=true
        v.style.cssText='position:fixed;width:1px;height:1px;opacity:0;pointer-events:none'
        v.setAttribute('aria-hidden','true');document.body.append(v)
        const stream=new Hls({maxBufferLength:6,liveSyncDurationCount:2,backBufferLength:0})
        let done=false, first:Reading|undefined, time=0, second=0
        const timeout=window.setTimeout(()=>finish(),40000)
        cancel=()=>{
          done=true;clearTimeout(timeout);clearTimeout(second)
          worker.terminate();stream.destroy();v.remove();v.pause();v.removeAttribute('src')
        }
        function finish(data?:Reading){
          if(done||id!==cycle)return
          cancel()
          clearTimeout(expiry)
          const ok=data&&fresh(data.time,Date.now())
          setReading(ok?data:null)
          setStatus(ok?'Updated':'No recent reading · retrying')
          if(ok)expiry=window.setTimeout(()=>{setReading(null);setStatus('Checking camera…')},data.time+90000-Date.now())
          next=window.setTimeout(sample,ok?55000:30000)
        }
        async function observe(){
          if(done)return
          time=stream.playingDate?.getTime()??NaN
          if(!fresh(time,Date.now())||(first&&time-first.time<900)){finish();return}
          try{
            const image=await createImageBitmap(v)
            if(done){image.close();return}
            worker.postMessage(image,[image])
          }catch{finish()}
        }
        worker.onerror=()=>finish()
        worker.onmessage=({data:hits})=>{
          if(!hits){finish();return}
          if(!first){
            first={time,hits}
            second=window.setTimeout(observe,1600)
          }else finish({time,hits:agree(first.hits,hits)})
        }
        v.addEventListener('playing',observe,{once:true})
        stream.on(Hls.Events.ERROR,(_,e)=>{if(e.fatal)finish()})
        stream.attachMedia(v)
        stream.on(Hls.Events.MANIFEST_PARSED,()=>{void v.play().catch(()=>finish())})
        stream.loadSource(source)
      }catch{
        if(id===cycle){clear();setStatus('Camera unavailable · retrying');next=window.setTimeout(sample,60000)}
      }
    }
    function visibility(){clear();if(!document.hidden)void sample()}
    document.addEventListener('visibilitychange',visibility)
    void sample()
    return ()=>{stopped=true;clear();document.removeEventListener('visibilitychange',visibility)}
  },[source])
  return {reading:source?reading:null,status}
}
