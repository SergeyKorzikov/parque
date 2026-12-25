import {metropoliaMinute} from './metropolia'
import {classifier} from './row'
import {profiles,state,aligned} from './views'
import {cameraMinute} from './clock'
const model=fetch(new URL('../row-v1.json',self.location.href)).then(r=>r.json()).then(classifier)
const canvas=new OffscreenCanvas(40,40)
const ctx=canvas.getContext('2d',{willReadFrequently:true})!
function gray(w=40,h=40){
  const bytes=ctx.getImageData(0,0,w,h).data
  return Float32Array.from({length:w*h},(_,i)=>.299*bytes[4*i]+.587*bytes[4*i+1]+.114*bytes[4*i+2])
}
function blocks(a:Float32Array,width:number,step:number){
  const out:number[]=[]
  for(let i=0;i<a.length;i++){
    const k=Math.floor(i/(width*step))*width/step+Math.floor(i%width/step)
    out[k]=(out[k]||0)+a[i]/(step*step)
  }
  return out
}
self.onmessage=async ({data:{frame,id}}:{data:{frame:ImageBitmap;id:string}})=>{
  try{
    const view=profiles.find(p=>p.id===id)!
    if(!view||frame.width!==view.width||frame.height!==view.height)throw Error('Camera layout changed')
    let minute=NaN
    if(id==='metropolia'){
      canvas.width=210;canvas.height=16
      ctx.drawImage(frame,210,1055,210,16,0,0,210,16)
      minute=metropoliaMinute(Uint8Array.from(gray(210,16)),Date.now())
      if(!Number.isFinite(minute))throw Error('Capture time unreadable')
    }
    if(id==='bay'){
      canvas.width=302;canvas.height=24
      ctx.drawImage(frame,250,1053,302,24,0,0,302,24)
      minute=cameraMinute(Uint8Array.from(gray(302,24)),Date.now())
      if(!Number.isFinite(minute))throw Error('Capture time unreadable')
    }
    canvas.width=200;canvas.height=120
    ctx.imageSmoothingQuality='high'
    ctx.drawImage(frame,0,0,200,120)
    if(!aligned(view,blocks(gray(200,120),200,40)))throw Error('Camera viewpoint changed')
    canvas.width=40;canvas.height=40
    const score=await model
    const states=view.boxes.map(([x,y,w,h],i)=>{
      ctx.drawImage(frame,x-(w>>1),y-(h>>1),w,h,0,0,40,40)
      const a=gray()
      let edge=0
      for(let j=80;j<a.length;j++)edge+=Math.abs(a[j]-a[j-80])
      return state(score(a),edge/1520,view.minEdge,blocks(a,40,4),view.slots?.[i])
    })
    self.postMessage({states,minute})
  }catch(error){self.postMessage({error:error instanceof Error?error.message:'Frame unavailable'})}
  finally{frame.close()}
}
