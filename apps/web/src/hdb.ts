import type {Parking} from './domain.ts'
export const endpoint = 'https://api.data.gov.sg/v1/transport/carpark-availability'
export type Registry = Record<string,[number,number,string]>
export const SG: [number,number] = [103.855,1.302]
export function parseHdb(payload: any, registry: Registry, now: number): Parking[] {
  const results = new Map<string, Parking>()
  for (const item of payload.items) for (const park of item.carpark_data) {
    const key = park?.carpark_number
    if (!Object.hasOwn(registry,key) || !Array.isArray(park.carpark_info)) continue
    const [lng,lat,address] = registry[key]
    const cars = park.carpark_info.filter((c:any)=>c?.lot_type==='C')
    if (cars.length!==1) continue
    const car = cars[0]
    if (![car.lots_available,car.total_lots].every(n=>/^\d+$/.test(n))) continue
    const available = Number(car.lots_available), total = Number(car.total_lots)
    if (!Number.isSafeInteger(total) || total<1 || available>total) continue
    const stamp = park.update_datetime
    if (typeof stamp!=='string' || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(stamp)) continue
    const time = Date.parse(stamp+'+08:00')
    if (!Number.isFinite(time) || time>now || (results.get(key)?.counts?.time??0)>=time) continue
    const recent = now-time<=600000
    results.set(key,{id:'hdb:'+key, name:key+' · '+address, coordinates:[lng,lat],
      source:'HDB · data.gov.sg',sourceUrl:'https://data.gov.sg/datasets/d_ca933a644e55d34fe21f28b8052fac63/view',
      mode:'real',kind:'facility',observedAt:null,status:recent?(available?'free':'occupied'):'unknown',
      counts:{available,total,time}})
  }
  if (!results.size) throw Error('No matching counts')
  return [...results.values()]
}
export function label(p:Parking) {
  return p.counts && p.status!=='unknown' ? p.counts.available+' of '+p.counts.total+' reported free' : 'Availability unknown'
}
