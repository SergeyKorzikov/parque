import {classifier,centers} from './row'
const model=fetch(new URL('./row-v1.json',new URL('../',self.location.href))).then(r=>r.json()).then(classifier)
const canvas=new OffscreenCanvas(40,40)
const ctx=canvas.getContext('2d',{willReadFrequently:true})!
function gray(){
  const bytes=ctx.getImageData(0,0,40,40).data
  return Float32Array.from({length:1600},(_,i)=>.299*bytes[4*i]+.587*bytes[4*i+1]+.114*bytes[4*i+2])
}
// The illuminated street runs diagonally between two darker building fronts.
function aligned(frame:ImageBitmap){
  ctx.drawImage(frame,1210,590,640,360,0,0,40,40)
  const a=gray()
  let street=0, edge=0
  for(let y=0;y<40;y++){
    const x=Math.round(31-y*.49)
    for(let j=-3;j<=3;j++){
      street+=a[y*40+x+j]
      edge+=a[y*40+4+j]+a[y*40+36+j]
    }
  }
  return street/280>edge/560+24
}
self.onmessage=async ({data:frame}:{data:ImageBitmap})=>{
  try{
    if(frame.width!==1920||frame.height!==1080||!aligned(frame))throw Error()
    const score=await model
    const hits=centers.map(([x,y])=>{
      ctx.drawImage(frame,1325+x-22,594+y-9,44,19,0,0,40,40)
      const a=gray()
      let edge=0
      for(let j=80;j<a.length;j++)edge+=Math.abs(a[j]-a[j-80])
      return edge/1520>18 && score(a)>=.95
    })
    self.postMessage(hits)
  }catch{ self.postMessage(null) }
  finally{frame.close()}
}
