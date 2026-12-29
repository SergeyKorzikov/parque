import {VectorTile} from '@mapbox/vector-tile'
import {PbfReader} from 'pbf'
import {fromTilePoint,type Parking} from './domain.ts'

export type TileKey = {z:number;x:number;y:number}
export const TILEJSON='https://tiles.openfreemap.org/planet'
// Only request the tiles intersecting the current street-level viewport.
export function visibleTileKeys(bounds:[number,number,number,number], z=14):TileKey[]{
  const [west,south,east,north]=bounds
  const n=2**z
  const clamp=(v:number)=>Math.max(0,Math.min(n-1,Math.floor(v)))
  const x=(lng:number)=>clamp((lng+180)/360*n)
  const y=(lat:number)=>clamp((1-Math.asinh(Math.tan(Math.max(-85.0511,Math.min(85.0511,lat))*Math.PI/180))/Math.PI)/2*n)
  if(!bounds.every(Number.isFinite)||west>east||south>north)return []
  const keys:TileKey[]=[]
  if((x(east)-x(west)+1)*(y(south)-y(north)+1)>16)return []
  for(let i=x(west);i<=x(east);i++)for(let j=y(north);j<=y(south);j++)keys.push({z,x:i,y:j})
  return keys
}
export function tileTemplate(value:unknown):string{
  if(typeof value!=='object'||!value||!('tiles' in value)||!Array.isArray(value.tiles))throw Error('Invalid map metadata')
  const template=value.tiles.find((s:unknown):s is string=>typeof s==='string'&&s.startsWith('https://tiles.openfreemap.org/')&&s.includes('{z}')&&s.includes('{x}')&&s.includes('{y}'))
  if(!template)throw Error('No parking tile source')
  return template
}
export function tileUrl(template:string,{x,y,z}:TileKey){
  return template.replace('{z}',String(z)).replace('{x}',String(x)).replace('{y}',String(y))
}
export function decodeParkingTile(buffer:ArrayBuffer,{x,y,z}:TileKey):Parking[]{
  const layer=new VectorTile(new PbfReader(buffer)).layers.poi
  if(!layer)return []
  const rows:Parking[]=[]
  for(let i=0;i<layer.length;i++){
    const f=layer.feature(i)
    if(f.type!==1||f.properties.subclass!=='parking')continue
    const feature=f.toGeoJSON(x,y,z)
    if(feature.geometry.type!=='Point')continue
    const p=fromTilePoint(feature.geometry.coordinates,feature.properties)
    if(p)rows.push(p)
  }
  return rows
}
