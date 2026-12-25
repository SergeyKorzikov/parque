import {useEffect,useState} from 'react'
import {fresh} from './row'
import {profiles,consensus,type State,type Profile} from './views'
export async function identify(source:string){
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(source))
  const key=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
  return profiles.find(p=>p.fingerprint===key)
}
export type Reading={time:number;states:State[]}
export type Live={profile:Profile;reading:Reading|null;status:string}
export function useRow(source:string,profile:Profile):Live {
  const [reading,setReading]=useState<Reading|null>(null)
  const [status,setStatus]=useState('Checking camera…')
  useEffect(()=>{
    setReading(null)
    if(!source)return
    let previous:State[]=[], previousTime=0
    let stopped=false, cycle=0, next=0, expiry=0
    let cancel=()=>{}
    function clear(){
      ++cycle; previous=[]; cancel(); clearTimeout(next);clearTimeout(expiry)
      setReading(null)
    }
    async function sample(){
      if(stopped||document.hidden)return
      const id=++cycle
      setStatus('Checking camera…')
      try{
        if(await identify(source)!==profile){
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
        let done=false, first:Reading|undefined, time=NaN, second=0, start=0, attempts=0
        const timeout=window.setTimeout(()=>finish(undefined,'Video timed out'),40000)
        cancel=()=>{
          done=true;clearTimeout(timeout);clearTimeout(second)
          worker.terminate();stream.destroy();v.remove();v.pause();v.removeAttribute('src')
        }
        function finish(data?:Reading,reason='No recent reading'){
          if(done||id!==cycle)return
          cancel()
          clearTimeout(expiry)
          const ok=data&&fresh(data.time,Date.now())
          if(!ok)previous=[]
          setReading(ok?data:null)
          setStatus(ok?'Updated':reason+' · retrying')
          if(ok)expiry=window.setTimeout(()=>{setReading(null);setStatus('Checking camera…')},data.time+90000-Date.now())
          next=window.setTimeout(sample,ok?55000:30000)
        }
        // The first playing event can precede a decoded frame or HLS clock.
        // Retry within the same bounded sample window, never fabricate time.
        function retry(reason:string){
          if(done)return
          if(++attempts>=4){finish(undefined,reason);return}
          second=window.setTimeout(observe,1800)
        }
        async function observe(){
          if(done)return
          if(v.readyState<2 || !v.videoWidth || !v.videoHeight){
            retry('Video still loading');return
          }
          time=stream.playingDate?.getTime()??NaN
          if(first&&v.currentTime-start<.9){retry('Video did not advance');return}
          start=v.currentTime
          try{
            const image=await createImageBitmap(v)
            if(done){image.close();return}
            worker.postMessage({frame:image,id:profile.id},[image])
          }catch{retry('Frame unavailable')}
        }
        worker.onerror=()=>finish(undefined,'Parking model unavailable')
        worker.onmessage=({data})=>{
          if(done)return
          if(!data||data.error){
            const message=['Camera layout changed','Camera viewpoint changed','Capture time unreadable'].includes(data?.error)
              ?data.error:'Frame analysis unavailable'
            retry(message);return
          }
          if(profile.id==='bay'||profile.id==='metropolia')time=data.minute
          if(!fresh(time,Date.now())||(first&&time<first.time)){
            retry('Capture time not current');return
          }
          const states:State[]=data.states
          if(!Array.isArray(states)||states.length!==profile.boxes.length||
             states.some(s=>s!=='occupied'&&s!=='unknown'&&s!=='free')){
            finish(undefined,'Invalid parking reading');return
          }
          if(!first){
            first={time,states}
            second=window.setTimeout(observe,1600)
          }else{
            const recent=time>previousTime&&time-previousTime<100000?previous:[]
            const result=consensus(first.states,states,recent)
            previous=states.map((s,i)=>s===first!.states[i]?s:'unknown')
            previousTime=time
            finish({time,states:result})
          }
        }
        v.addEventListener('playing',observe,{once:true})
        stream.on(Hls.Events.ERROR,(_,e)=>{if(e.fatal)finish(undefined,e.type===Hls.ErrorTypes.NETWORK_ERROR?'Video source unreachable':'Playback unavailable')})
        stream.attachMedia(v)
        stream.on(Hls.Events.MANIFEST_PARSED,()=>{void v.play().catch(()=>finish(undefined,'Playback unavailable'))})
        stream.loadSource(source)
      }catch{
        if(id===cycle){clear();setStatus('Camera unavailable · retrying');next=window.setTimeout(sample,60000)}
      }
    }
    function visibility(){clear();if(!document.hidden)void sample()}
    document.addEventListener('visibilitychange',visibility)
    void sample()
    return ()=>{stopped=true;clear();document.removeEventListener('visibilitychange',visibility)}
  },[source,profile])
  return {profile,reading:source?reading:null,status}
}
