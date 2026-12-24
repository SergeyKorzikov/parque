// 11 by 16 binary font prototypes from the fixed on-screen clock.
const digits=[[48, 204, 390, 258, 258, 258, 771, 771, 771, 771, 258, 258, 258, 390, 204, 48], [96, 112, 104, 100, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96], [56, 198, 128, 384, 384, 128, 128, 64, 64, 32, 16, 8, 4, 2, 3, 1023], [112, 396, 256, 256, 768, 256, 128, 120, 192, 256, 256, 768, 768, 256, 194, 56], [384, 448, 320, 1312, 432, 400, 392, 392, 388, 386, 386, 2047, 384, 384, 384, 384], [188, 4, 4, 4, 4, 6, 52, 132, 0, 768, 768, 256, 0, 256, 196, 56], [192, 24, 12, 6, 2, 2, 98, 395, 259, 771, 771, 770, 258, 262, 204, 48], [1023, 256, 256, 0, 128, 128, 192, 0, 64, 32, 32, 48, 16, 24, 0, 8], [32, 196, 132, 390, 390, 132, 200, 88, 204, 390, 256, 771, 771, 258, 206, 48], [16, 204, 386, 258, 259, 771, 771, 770, 770, 304, 256, 256, 384, 192, 32, 10]]
const columns=[213,225,239,251,277,290,316,329,356,368,394,407]
function count(bits:number){
  let n=0
  for(;bits;bits&=bits-1)n++
  return n
}
export function metropoliaMinute(image:Uint8Array,now:number){
  // 210..419 inclusive, starting on scan line 1055.
  if(image.length!==210*16)return NaN
  let text=''
  for(const column of columns){
    const scores=digits.map(()=>0)
    for(const shift of [-1,0,1])for(const threshold of [185,210,230,245]){
      const rows:number[]=[]
      for(let y=0;y<16;y++){
        let bits=0
        for(let x=0;x<11;x++)if(image[y*210+column-210+shift+x]>threshold)bits|=1<<x
        rows.push(bits)
      }
      digits.forEach((glyph,d)=>{
        let common=0,total=0
        for(let y=0;y<16;y++){
          common+=count(glyph[y]&rows[y])
          total+=count(glyph[y]|rows[y])
        }
        scores[d]=Math.max(scores[d],common/total)
      })
    }
    const best=Math.max(...scores)
    const digit=scores.indexOf(best)
    if(best<(column===368 ? .46 : .62)||scores.some((s,i)=>i!==digit&&best-s<.012))return NaN
    text+=digit
  }
  for(const delta of [0,60000]){
    const start=Math.floor(now/60000)*60000-delta
    const moscow=new Date(start+10800000).toISOString().replace(/\D/g,'')
    if(text===moscow.slice(0,12))return start
  }
  return NaN
}
