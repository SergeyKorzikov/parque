import {profiles} from './views.ts'
import {fresh} from './row.ts'
import {publicViews} from './publicViews.ts'
import type {Live} from './useRow'
import type {Coordinates} from './domain'

/** Profile geometry is independent of video permission and availability. */
export function cameraRows(enabled:boolean,sources:Record<string,string>,results:Record<string,Live>,local:boolean,remote:Record<string,Live>,bounds?:[number,number,number,number]):Live[]{
  if(!enabled)return []
  return profiles.map(profile=>{
    if(local)return remote[profile.id]??{profile,reading:null,status:'Awaiting local camera data'}
    if(!sources[profile.id])return {profile,reading:null,status:'Connect a permitted feed'}
    const [x,y]=profile.area
    if(bounds&&(x<bounds[0]||y<bounds[1]||x>bounds[2]||y>bounds[3]))return {profile,reading:null,status:'Outside map view'}
    const result=results[profile.id]
    return result?.reading&&!fresh(result.reading.time,Date.now())?{profile,reading:null,status:'Awaiting current frame'}:result??{profile,reading:null,status:'Checking camera…'}
  })
}
export const overviewPoints:Coordinates[]=[...profiles.map(p=>p.area),...publicViews.filter(p=>!p.relatedProfile).map(p=>p.area)]
export const overviewBounds:[Coordinates,Coordinates]=[
  [Math.min(...overviewPoints.map(p=>p[0])),Math.min(...overviewPoints.map(p=>p[1]))],
  [Math.max(...overviewPoints.map(p=>p[0])),Math.max(...overviewPoints.map(p=>p[1]))]
]
export const sourceStorageKey='parque-permitted-camera-session-v1'
/** Only locally entered, fingerprint-matched feed URLs may be remembered. */
export function savedSourceValues(value:string|null):string[]{
  try{
    const parsed:unknown=JSON.parse(value??'[]')
    return Array.isArray(parsed)?parsed.filter((x):x is string=>typeof x==='string'&&x.startsWith('https://')).slice(0,profiles.length):[]
  }catch{return []}
}
