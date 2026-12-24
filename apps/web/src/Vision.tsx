import {useState} from 'react'

export function Vision(){
  const [frames,setFrames]=useState<number[][][]>([])
  const [index,select]=useState(0)
  const [truth,toggle]=useState(false)
  const [error,setError]=useState(false)
  const rows=frames[index]
  if(!rows)return <button className="source-link" onClick={async()=>{
    try{const res=await fetch('./frames.json');setFrames(await res.json())}catch{setError(true)}
  }}>{error?'Retry vision results':'View historical vision results →'}</button>
  const col=truth?5:4
  return <section className="vision">
    <strong>Brazil · archived frame {index+1} / {frames.length}</strong>
    <input aria-label="Frame" type="range" min="1" max={frames.length} value={index+1} onChange={e=>select(+e.target.value-1)}/>
    <div className="mode-switch"><button className={!truth?'active':''} onClick={()=>toggle(false)}>Fusion</button><button className={truth?'active':''} onClick={()=>toggle(true)}>Labels</button></div>
    <svg viewBox="0 0 640 640" aria-label="Parking rectangles in image coordinates">{rows.map((r,i)=><rect key={i} x={r[0]} y={r[1]} width={r[2]} height={r[3]} fill={['#39cf98','#f06c70','#848991'][r[col]]} stroke="#17191a"/>)}</svg>
    <div className="legend-items">{['Free','Occupied','Unknown'].map((v,i)=><span key={v}><i className={'dot '+v.toLowerCase()}/>{v} {rows.filter(r=>r[col]===i).length}</span>)}</div>
    <p>Supplied regions · no live video. Derived from <a href="https://huggingface.co/datasets/ajankelo/pklot_50">ajankelo / PKLot 50</a>, Almeida et al. (2015), <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Boxes rounded, predictions added.</p>
  </section>
}
