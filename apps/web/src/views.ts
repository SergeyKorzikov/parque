import type {Coordinates} from './domain'
export type Box=[number,number,number,number]
export type State='occupied'|'free'|'unknown'
export type Slot={point:Coordinates;designated:boolean;emptyReference:number[]}
export type Profile={
  id:string; name:string; page:string; area:Coordinates; fingerprint:string; width:number; height:number
  boxes:Box[]; alignment:number[]; daylightAlignment?:number[]; minEdge:number; slots?:Slot[]
}
export const profiles:Profile[]=[
  {id:'metropolia',name:'Metropolia',page:'https://cam-world.ru/cams/volgogradskiy-prospekt-00018294',area:[37.69207,55.72056],width:1920,height:1080,
    fingerprint:'761db173f7f920c3e11590913fa9875cf91a8f26f479415ab63cc5c1966c4209',
    boxes:[[797,1054,38,31],[841,1011,33,32],[866,979,27,29],[886,944,26,24],[907,773,15,14],[921,755,19,20],[941,730,19,17],[760,1026,35,31],[784,1000,35,29],[810,971,33,29],[829,941,27,28],[847,912,21,26],[859,888,23,26],[867,865,22,22],[878,842,20,22],[900,922,20,23],[912,888,18,21],[919,862,16,21],[935,814,17,20],[947,795,15,18]],
    alignment:[78,74,76,84,74,52,65,83,83,47,58,114,102,62,41],daylightAlignment:[150,126,124,180,175,72,79,100,186,160,78,134,188,207,203],minEdge:10},
  {id:'salaryevo',name:'Salaryevo Park',page:'https://camrealtime.ru/zhilye-kompleksy-moskvy-kamery-onlajn/',area:[37.417,55.612],width:1920,height:1080,
    fingerprint:'5a5e66f0a7b1aed06081fa2442215d3f24fac05ced3f740932597c1dce3fa57a',
    boxes:[[1451,910,50,27],[1484,883,28,16],[1493,873,44,19],[1507,864,37,20],[1522,852,38,22],[1537,843,35,18],[1550,833,34,19],[1566,817,41,27]],
    alignment:[89,119,125,133,112,61,59,70,78,90,76,61,85,154,121],daylightAlignment:[148,144,142,136,144,118,70,62,58,74,174,158,132,121,116],minEdge:18},
  {id:'green',name:'Green Park',page:'https://www.webcam-oko.ru/moskva-zhiloy-kvartal-grin-park/',area:[37.624,55.853],width:1280,height:720,
    fingerprint:'f3cb1fa1042e6c796e63203c799b6efe05088756ad818f635aeeb335c181241b',
    boxes:[[296,616,53,37],[347,600,49,36],[392,582,50,32],[435,567,44,26]],
    alignment:[56,54,67,55,57,119,133,88,93,75,66,102,96,58,118],daylightAlignment:[104,117,130,122,114,131,124,117,122,128,156,132,122,126,152],minEdge:11},
  {id:'bay',name:'City Bay',page:'https://cam-world.ru/cams/veb-kamera-zhk-siti-bey-vid-na-kvartal-atlantik-00015595',area:[37.39944,55.83111],width:1920,height:1080,
    fingerprint:'d4b0367fa4125508092886ec9308f4ecdf966eac0d30eef6793de5a9f1347945',
    boxes:[[950,1040,92,58],[1118,1029,85,44],[1186,1000,101,44],[1287,984,99,55],[1393,959,46,39],[1035,1027,60,43]],
    alignment:[93,109,93,94,94,125,138,106,101,109,96,104,95,109,131],daylightAlignment:[116,198,122,180,163,99,99,106,166,132,87,95,101,116,115],minEdge:5}
]
export function correlation(a:number[],b:number[]){
  if(a.length!==b.length||!a.length)return 0
  const avg=(v:number[])=>v.reduce((x,y)=>x+y,0)/v.length
  const x=avg(a),y=avg(b)
  let xy=0,xx=0,yy=0
  for(let i=0;i<a.length;i++){
    xy+=(a[i]-x)*(b[i]-y)
    xx+=(a[i]-x)**2
    yy+=(b[i]-y)**2
  }
  return xx*yy>0 ? xy/Math.sqrt(xx*yy):0
}
/** Each reference comes from the same reviewed fixed viewpoint and is tested
 * independently. Daylight and night references must not be averaged together. */
export function aligned(profile:Profile, signature:number[]){
  return [profile.alignment,profile.daylightAlignment].some(ref=>ref&&correlation(signature,ref)>=.78)
}
export function state(score:number,edge:number,minEdge:number,texture:number[],slot?:Slot):State{
  if(score>=.95 && edge>=minEdge)return 'occupied'
  if(score<=.05 && edge>2 && slot?.designated && texture.length===100 &&
     correlation(texture,slot.emptyReference)>.93)return 'free'
  return 'unknown'
}
export function consensus(first:State[],last:State[],previous:State[]):State[]{
  return last.map((s,i)=>s!==first[i]||s==='free'&&previous[i]!=='free'?'unknown':s)
}
