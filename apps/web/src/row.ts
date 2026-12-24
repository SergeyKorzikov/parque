// Normalized 40 x 40 grayscale input, four fused PyTorch Conv/BN/ReLU/MaxPool blocks.
type Block = {w:string;s:number[];b:number[]}
export type Weights = {layers:Block[]; w:number[][]; b:number[]}
export function classifier(net:Weights) {
  const layers=net.layers.map(layer=>{
    const data=Int8Array.from(atob(layer.w),c=>c.charCodeAt(0))
    return {...layer,weights:Float32Array.from(data,(v,i)=>v*layer.s[Math.floor(i*layer.s.length/data.length)])}
  })
  return (pixels:Float32Array)=>{
    const mean=pixels.reduce((a,b)=>a+b,0)/pixels.length
    const sd=Math.sqrt(pixels.reduce((a,b)=>a+(b-mean)**2,0)/(pixels.length-1))
    let a=pixels.map(x=>(x-mean)/Math.max(sd,10)), size=40, channels=1
    for(const {b,weights} of layers){
      const next=size>>1
      const out=new Float32Array(next*next*b.length)
      for(let c=0;c<b.length;c++){
        const plane=new Float32Array(size*size).fill(b[c])
        for(let ic=0;ic<channels;ic++){
          for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
            const k=weights[(c*channels+ic)*9+(dy+1)*3+dx+1]
            for(let y=Math.max(0,-dy);y<size-Math.max(0,dy);y++){
              const offset=(ic*size+dy)*size+dx
              for(let j=y*size+Math.max(0,-dx),end=(y+1)*size-Math.max(0,dx);j<end;j++)
                plane[j]+=a[j+offset]*k
            }
          }
        }
        for(let y=0;y<next;y++)for(let x=0;x<next;x++){
          const j=2*y*size+2*x
          out[(c*next+y)*next+x]=Math.max(0,plane[j],plane[j+1],plane[j+size],plane[j+size+1])
        }
      }
      a=out; size=next; channels=b.length
    }
    let delta=net.b[1]-net.b[0]
    for(let i=0;i<a.length;i++)delta+=a[i]*(net.w[1][i>>2]-net.w[0][i>>2])/4
    return 1/(1+Math.exp(-delta))
  }
}

export const centers=[[127,309],[155,289],[169,277],[185,267],[201,256],[212,242],[225,232],[245,215]]
export const fresh=(time:number,now:number)=>Number.isFinite(time)&&time<=now+3000&&now-time<90000
export function agree(first:boolean[],second:boolean[]){
  return centers.map((_,i)=>first[i]===true && second[i]===true)
}
