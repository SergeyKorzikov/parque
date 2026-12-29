import { test } from 'node:test'
import assert from 'node:assert/strict'
import { DEMO_COVERAGE, DEMO_PARKING, fromTilePoint, observationLabel, toGeoJSON, formatObservationTime, isValidCoordinates } from './domain.ts'

test('real tile data is never treated as an availability observation', () => {
  const parking = fromTilePoint([37.61, 55.75], { subclass: 'parking', name: 'Test', status: 'free' })
  assert.equal(parking?.kind, 'facility')
  assert.equal(parking?.mode, 'real')
  assert.equal(parking?.status, 'unknown')
  assert.equal(parking?.observedAt, null)
  assert.equal(observationLabel(parking!), 'Availability unknown')
})
test('rejects other POIs and invalid positions', () => {
  assert.equal(fromTilePoint([37.61, 55.75], { subclass: 'fuel' }), null)
  assert.equal(fromTilePoint([181, 55.75], { subclass: 'parking' }), null)
  assert.equal(isValidCoordinates([NaN, 0]), false)
})
test('synthetic fixture is isolated and marked demo', () => {
  assert.equal(DEMO_PARKING.length, 8)
  assert.ok(DEMO_PARKING.every(p => p.mode === 'demo'))
  assert.equal(DEMO_COVERAGE.properties?.mode, 'demo')
  assert.equal(new Set(DEMO_PARKING.map(p => p.id)).size, DEMO_PARKING.length)
  assert.equal(toGeoJSON(DEMO_PARKING).features.length, DEMO_PARKING.length)
})
test('last-known and missing observations are labelled honestly', () => {
  assert.equal(observationLabel(DEMO_PARKING[0]), 'Was free')
  assert.equal(observationLabel(DEMO_PARKING[1]), 'Was occupied')
  assert.equal(observationLabel(DEMO_PARKING[3]), 'Availability unknown')
  assert.equal(formatObservationTime(null), 'Observation time unknown')
  assert.equal(formatObservationTime('invalid'), 'Observation time unknown')
})

import {parseHdb,type Registry} from './hdb.ts'
const registry:Registry={A:[103.85,1.3,'One']}
const now=Date.parse('2026-01-01T00:00:00Z')
function source(time:string, free='3', type='C'){
  return {items:[{carpark_data:[{carpark_number:'A',update_datetime:'2026-01-01T'+time,
    carpark_info:[{lot_type:type,lots_available:free,total_lots:'10'}]}]}]}
}
test('HDB facility counts use local update time and expire',()=>{
  assert.equal(parseHdb(source('07:59:00'),registry,now)[0].status,'free')
  assert.equal(parseHdb(source('07:59:00','0'),registry,now)[0].status,'occupied')
  assert.equal(parseHdb(source('07:49:00'),registry,now)[0].status,'unknown')
  assert.equal(parseHdb(source('07:59:00'),registry,now)[0].observedAt,null)
})
test('reject future, invalid, unmapped and motorcycle-only counts',()=>{
  for(const row of [source('08:01:00'),source('07:59:00','11'),source('07:59:00','2','Y')])
    assert.throws(()=>parseHdb(row,registry,now))
  assert.throws(()=>parseHdb(source('07:59:00'),{},now))
})

import { fresh } from './row.ts'
test('row reading expires and future or missing camera times fail closed',()=>{
  assert.ok(fresh(10001,100000))
  assert.ok(!fresh(10000,100000))
  assert.ok(!fresh(NaN,100000))
  assert.ok(!fresh(104000,100000))
})
test('a single frame cannot mark a position occupied',()=>{
  assert.deepEqual(consensus(['occupied','occupied','unknown'],['occupied','unknown','occupied'],[]),['occupied','unknown','unknown'])
})

import { readFileSync } from 'node:fs'
import { classifier } from './row.ts'
test('quantized row model matches PyTorch reference predictions',()=>{
  const net=classifier(JSON.parse(readFileSync(new URL('../public/row-v1.json',import.meta.url),'utf8')))
  const reference=[2.2371e-14,.99968767,2.7408e-20]
  for(const [i,expected] of reference.entries()){
    const score=net(Float32Array.from({length:1600},(_,j)=>j*(i+1)*7%113))
    assert.ok(Math.abs(score-expected)<.001)
  }
})

import { consensus,profiles,state } from './views.ts'
import { cameraMinute } from './clock.ts'
test('a low score is insufficient for a free bay',()=>{
  const ref=Array.from({length:100},(_,i)=>i)
  const slot={point:[37,55] as [number,number],designated:true,emptyReference:ref}
  assert.equal(state(.01,4,9,ref),'unknown')
  assert.equal(state(.01,4,9,ref,{...slot,designated:false}),'unknown')
  assert.equal(state(.01,4,9,ref.map(x=>99-x),slot),'unknown')
  assert.equal(state(.01,4,9,ref,slot),'free')
  assert.deepEqual(consensus(['free'],['free'],[]),['unknown'])
  assert.deepEqual(consensus(['free'],['free'],['free']),['free'])
  assert.deepEqual(consensus(['unknown'],['free'],['free']),['unknown'])
})
test('reject uniform views, illegible clocks and duplicate profiles',()=>{
  assert.equal(state(.99,0,8,[]),'unknown')
  assert.ok(Number.isNaN(cameraMinute(new Uint8Array(302*24),Date.now())))
  assert.equal(new Set(profiles.map(p=>p.fingerprint)).size,profiles.length)
  for(const p of profiles){
    assert.equal(p.alignment.length,15)
    for(const [x,y,w,h] of p.boxes)assert.ok(x>=w/2&&x+w/2<=p.width&&y>=h/2&&y+h/2<=p.height)
  }
})

import {metropoliaMinute} from './metropolia.ts'
test('Metropolia rejects truncated, black and overexposed timestamps',()=>{
  for(const img of [new Uint8Array(0),new Uint8Array(3360),new Uint8Array(3360).fill(255)]){
    assert.ok(Number.isNaN(metropoliaMinute(img,Date.now())))
  }
})

import {publicViews} from './publicViews.ts'
test('public viewing pages never supply an occupancy observation',()=>{
  assert.ok(publicViews.length>0)
  assert.equal(new Set(publicViews.map(v=>v.id)).size,publicViews.length)
  for(const view of publicViews){
    assert.equal(view.availability,'unknown')
    assert.ok(isValidCoordinates(view.area))
    assert.equal(new URL(view.page).protocol,'https:')
    assert.ok(!view.page.includes('.m3u8'))
    assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(view.checked))
    for(const extra of view.additionalViews??[]){
      assert.notEqual(extra.page,view.page)
      assert.equal(new URL(extra.page).protocol,'https:')
      assert.ok(!extra.page.includes('.m3u8'))
      assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(extra.checked))
    }
  }
})

import {aligned} from './views.ts'
test('reviewed daylight references restore the same view without accepting different daylight scenes',()=>{
  for(const profile of profiles){
    assert.ok(profile.daylightAlignment)
    assert.equal(aligned(profile,profile.daylightAlignment!),true)
    assert.equal(aligned(profile,profile.alignment),true)
    assert.equal(aligned(profile,Array(15).fill(140)),false)
    for(const other of profiles){
      if(other.id!==profile.id)assert.equal(aligned(profile,other.daylightAlignment!),false,
        profile.id+' rejects '+other.id)
    }
  }
})

test('daytime reviewed row additions remain approximate positions, not legal bays',()=>{
  const metropolia=profiles.find(p=>p.id==='metropolia')!
  const bay=profiles.find(p=>p.id==='bay')!
  assert.equal(metropolia.boxes.length,20)
  assert.equal(bay.boxes.length,6)
  assert.equal(profiles.reduce((n,p)=>n+p.boxes.length,0),38)
  for(const p of profiles){
    assert.equal(new Set(p.boxes.map(b=>b.join(','))).size,p.boxes.length)
    assert.ok(!p.slots?.some(s=>s.designated))
    for(const [x,y,w,h] of p.boxes){
      assert.ok(w>0&&h>0&&x-(w>>1)>=0&&y-(h>>1)>=0)
      assert.ok(x-(w>>1)+w<=p.width&&y-(h>>1)+h<=p.height)
    }
  }
})

import {clockGlyphs} from './clock.ts'
test('City Bay overlay reads independently on dark and bright backgrounds, rejects stale or absent text',()=>{
  const now=Date.UTC(2026,11,25,8,9,20)
  const text='251220261109'
  const offsets=[254,272,308,326,362,380,398,416,452,470,506,524]
  for(const background of [20,224]){
    const frame=new Uint8Array(302*24).fill(background)
    for(let i=0;i<offsets.length;i++)for(let y=0;y<22;y++)for(let x=0;x<18;x++){
      if(clockGlyphs[Number(text[i])][y]&(1<<x))
        frame[(y+1)*302+offsets[i]-250+x]=255
    }
    assert.equal(cameraMinute(frame,now),Date.UTC(2026,11,25,8,9))
    assert.ok(Number.isNaN(cameraMinute(frame,now+300000)))
  }
  for(const bad of [new Uint8Array(0),new Uint8Array(302*24).fill(255),new Uint8Array(302*24).fill(225)]){
    assert.ok(Number.isNaN(cameraMinute(bad,now)))
  }
})


import {cameraRows,observedRows,validReading,savedSourceValues} from './cameraHome.ts'
import {visibleTileKeys,tileTemplate,tileUrl} from './parkingTiles.ts'
test('clean Moscow home never renders an unobserved camera site',()=>{
  const rows=cameraRows(true,{},{},false,{})
  assert.equal(rows.length,profiles.length)
  assert.ok(rows.every(r=>r.reading===null))
  assert.deepEqual(observedRows(rows),[])
  assert.deepEqual(cameraRows(false,{},{},false,{}),[])
  assert.deepEqual(savedSourceValues('bad'),[])
  assert.deepEqual(savedSourceValues(JSON.stringify([null,'http://example.test/a','https://example.test/a'])),['https://example.test/a'])
})
test('only fresh verified parking readings can enter the public map automatically',()=>{
  const profile=profiles[0],time=Date.now(),states=profile.boxes.map(()=> 'unknown' as const)
  const reading={time,states:['occupied',...states.slice(1)] as import('./views.ts').State[]}
  const live={profile,reading,status:'Updated'}
  const rows=cameraRows(true,{},{},false,{[profile.id]:live})
  assert.deepEqual(observedRows(rows)[0].reading,reading)
  assert.equal(observedRows(rows,time+90000).length,0)
  assert.deepEqual(observedRows([{profile,reading:{time,states},status:'Updated'}]),[])
  assert.equal(validReading(profile,{time,states:['free',...states.slice(1)]},time),null)
  assert.equal(validReading(profile,{time,states:['occupied']},time),null)
  assert.equal(validReading(profile,{time:time+4000,states:reading.states},time),null)
})
test('raster fallback reads only bounded visible parking tiles',()=>{
  const keys=visibleTileKeys([37.60,55.75,37.63,55.77])
  assert.ok(keys.length>0&&keys.length<=16)
  assert.ok(keys.every(k=>k.z===14))
  assert.deepEqual(visibleTileKeys([0,0,180,70]),[])
  assert.throws(()=>tileTemplate({tiles:['https://example.test/{z}/{x}/{y}']}))
  const url=tileTemplate({tiles:['https://tiles.openfreemap.org/planet/{z}/{x}/{y}.pbf']})
  assert.equal(tileUrl(url,{z:14,x:9904,y:5121}),'https://tiles.openfreemap.org/planet/14/9904/5121.pbf')
})
