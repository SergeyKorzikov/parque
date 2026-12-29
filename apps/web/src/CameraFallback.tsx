import {overviewBounds} from './cameraHome'
import {profiles} from './views'
import {publicViews} from './publicViews'
import type {Live} from './useRow'
import type {Coordinates} from './domain'

/** Independent geographic overview when the basemap/WebGL fails. No invented road geometry. */
function position(point:Coordinates){
  const [a,b]=overviewBounds
  return {left:100*(point[0]-a[0])/(b[0]-a[0])+'%',top:100*(b[1]-point[1])/(b[1]-a[1])+'%'}
}
export function CameraFallback({live,showPublic,loading}:{live:Live[];showPublic:boolean;loading:boolean}){
  return <section className="camera-fallback" aria-label="Moscow camera area overview">
    <div className="fallback-caption"><strong>Moscow camera areas</strong><span>{loading?'Loading street map…':'Street map unavailable · geographic overview'}</span></div>
    <div className="fallback-plot">
      <span className="fallback-north">N ↑</span>
      {profiles.map((p,i)=>{
        const reading=live.find(r=>r.profile.id===p.id)?.reading
        const count=reading?.states.filter(s=>s==='occupied').length
        return <a className="fallback-marker profile" style={position(p.area)} key={p.id} href={p.page} target="_blank" rel="noreferrer" data-fallback-profile={p.id} aria-label={p.name+' parking camera area · '+(reading?count+' likely occupied':'Availability unknown')}>
          <span className="fallback-number">{i+1}</span><strong>{p.name}</strong>
        </a>
      })}
      {showPublic&&publicViews.filter(v=>!v.relatedProfile).map(v=>
        <a className="fallback-marker viewing" key={v.id} style={position(v.area)} target="_blank" rel="noreferrer" href={v.page} data-fallback-view={v.id} aria-label={v.name+' public view · no availability data'}>
          <span>○</span><strong>{v.name}</strong>
        </a>
      )}
    </div>
    <p className="fallback-legend"><span>● Parking camera area</span><span>○ Public view</span></p>
    <small>Approximate source areas · No street geometry or individual spaces</small>
  </section>
}
