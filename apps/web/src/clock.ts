export const clockGlyphs=[[4032, 8160, 15600, 28728, 28728, 24600, 57372, 57372, 57372, 57372, 57372, 57372, 57372, 57372, 57372, 24600, 28728, 28728, 15600, 8160, 4032, 0], [3584, 3968, 4032, 3808, 3696, 3616, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 3584, 512, 0], [4032, 8176, 15484, 28696, 28672, 28672, 28672, 28672, 12288, 14336, 7168, 3584, 1792, 896, 448, 224, 112, 56, 28, 65532, 65516, 0], [2016, 8184, 7804, 14344, 14336, 14336, 14336, 6144, 7680, 2016, 4064, 15872, 14336, 28672, 28672, 28672, 28672, 14336, 15900, 8184, 2032, 0], [7168, 7680, 7680, 6912, 8064, 7552, 7360, 7392, 7264, 7280, 7224, 7192, 7196, 7182, 65532, 65534, 7168, 7168, 7168, 7168, 4096, 0], [16368, 16368, 48, 48, 56, 56, 56, 56, 2040, 8184, 15920, 30720, 28672, 28672, 28672, 28672, 28672, 14336, 15416, 8184, 2032, 0], [16128, 16320, 992, 112, 56, 56, 24, 28, 3996, 16348, 30844, 57404, 57372, 57372, 57372, 57372, 57368, 28728, 30960, 16352, 3968, 0], [65532, 65532, 57344, 24576, 28672, 28672, 14336, 14336, 6144, 7168, 3072, 3584, 3584, 1792, 1792, 896, 896, 384, 448, 448, 224, 0], [4032, 16368, 14448, 28728, 28728, 28728, 28728, 14448, 7392, 4032, 8160, 15600, 28728, 57372, 57372, 57372, 57372, 57372, 30840, 16368, 4032, 0], [1984, 4080, 15480, 28728, 24604, 57372, 57372, 57372, 57372, 61468, 63608, 61424, 59360, 57344, 24576, 28672, 28672, 14336, 7680, 4080, 1008, 0]]
// Read the fixed UTC+3 overlay on the City Bay view. Match only visible digits.
// A minute has no known seconds, so use its start as a lower bound.
export function cameraMinute(gray:Uint8Array,now:number){
  if(gray.length!==302*24)return NaN
  const offsets=[254,272,308,326,362,380,398,416,452,470,506,524]
  let text=''
  for(const x of offsets){
    // Daylight snow can be brighter than the original fixed threshold.
    // Recognize each digit independently before checking the current time.
    const scores=Array<number>(10).fill(0)
    for(const dx of [-1,0,1])for(const dy of [-1,0,1])for(const threshold of [185,200,210,220,230,240,248]){

      const masks:number[]=[]
      for(let y=0;y<22;y++){
        let mask=0
        for(let j=0;j<18;j++)if(gray[(y+1+dy)*302+x-250+j+dx]>threshold)mask|=1<<j
        masks.push(mask)
      }
      for(let k=0;k<10;k++){
        let intersection=0,total=0
        for(let y=0;y<22;y++){
          const a=clockGlyphs[k][y], b=masks[y]
          for(let v=a&b;v;v&=v-1)intersection++
          for(let v=a|b;v;v&=v-1)total++
        }
        scores[k]=Math.max(scores[k],intersection/Math.max(1,total))
      }
    }
    const best=Math.max(...scores), digit=scores.indexOf(best)
    if(best<.58 || scores.some((score,i)=>i!==digit&&best-score<.025))return NaN
    text+=digit
  }
  for(const delta of [0,-60000]){
    const time=Math.floor(now/60000)*60000+delta
    const iso=new Date(time+10800000).toISOString()
    if(iso.slice(8,10)+iso.slice(5,7)+iso.slice(0,4)+iso.slice(11,13)+iso.slice(14,16)===text)return time
  }
  return NaN
}
