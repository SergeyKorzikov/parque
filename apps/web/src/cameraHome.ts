import {profiles} from './views.ts'
import {fresh} from './row.ts'
import type {Live, Reading} from './useRow'

/** A source registry is implementation detail, not a map of parking facilities. */
export function validReading(profile:typeof profiles[number], value:unknown, now=Date.now()):Reading|null{
  if(typeof value!=='object'||value===null)return null
  const r=value as Partial<Reading>
  if(typeof r.time!=='number'||!fresh(r.time,now)||!Array.isArray(r.states)||r.states.length!==profile.boxes.length)return null
  if(!r.states.every((s,i)=>s==='occupied'||s==='unknown'||(s==='free'&&profile.slots?.[i]?.designated)))return null
  return {time:r.time,states:[...r.states]}
}
export function cameraRows(enabled:boolean,sources:Record<string,string>,results:Record<string,Live>,local:boolean,remote:Record<string,Live>):Live[]{
  if(!enabled)return []
  return profiles.map(profile=>{
    const localReading=local?null:validReading(profile,results[profile.id]?.reading)
    const serverReading=validReading(profile,remote[profile.id]?.reading)
    const reading=localReading&&serverReading?(localReading.time>=serverReading.time?localReading:serverReading):localReading??serverReading
    return {profile,reading,status:reading?'Updated':sources[profile.id]?'Awaiting current observation':'No live observation'}
  })
}
/** An all-unknown or expired result must never produce a map marker. */
export function observedRows(rows:Live[],now=Date.now()):Live[]{
  return rows.flatMap(r=>{
    const reading=validReading(r.profile,r.reading,now)
    return reading&&reading.states.some(s=>s!=='unknown')?[{...r,reading}]:[]
  })
}
export const sourceStorageKey='parque-permitted-camera-session-v1'
/** Only locally entered, fingerprint-matched feed URLs may be remembered. */
export function savedSourceValues(value:string|null):string[]{
  try{
    const parsed:unknown=JSON.parse(value??'[]')
    return Array.isArray(parsed)?parsed.filter((x):x is string=>typeof x==='string'&&x.startsWith('https://')).slice(0,profiles.length):[]
  }catch{return []}
}
