import {useEffect,useState} from 'react'
import {endpoint,parseHdb,type Registry} from './hdb'
import type {Parking} from './domain'

export function useHdb(active:boolean){
  const [rows,setRows]=useState<Parking[]>([])
  const [message,setMessage]=useState('Loading HDB…')
  useEffect(()=>{
    if(!active){setRows([]);setMessage('Loading HDB…');return}
    let generation=0
    let registry:Registry|undefined, stopped=false, timer=0, delay=60000
    const controller=new AbortController()
    async function get(url:string){
      const response=await fetch(url,{signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])})
      if(!response.ok) throw Error(String(response.status))
      return response.json()
    }
    async function update(){
      if(stopped || document.hidden)return
      const token=++generation
      try{
        registry ??= await get('./hdb.json')
        const data=await get(endpoint)
        const next=parseHdb(data,registry!,Date.now())
        if(stopped || document.hidden)return
        if(token!==generation)return
        setRows(next)
        setMessage(next.filter(p=>p.status!=='unknown').length+' recent · '+next.length+' matched')
        delay=60000
      }catch{
        if(stopped || token!==generation)return
        setRows([])
        setMessage('HDB unavailable · retrying')
        delay=Math.min(300000,delay*2)
      }
      timer=window.setTimeout(update,delay)
    }
    function visibility(){
      generation++
      clearTimeout(timer)
      setRows([])
      setMessage('Loading HDB…')
      if(!document.hidden)void update()
    }
    document.addEventListener('visibilitychange',visibility)
    void update()
    return ()=>{stopped=true;controller.abort();clearTimeout(timer);document.removeEventListener('visibilitychange',visibility)}
  },[active])
  return {rows,message}
}
