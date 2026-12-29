import type {Coordinates} from './domain'

/** Public viewing pages, separate from automated parking observations.
 * area is the public landmark's approximate center, never a camera location.
 * A historical live check does not guarantee current video availability.
 */
export type PublicView = {
  id:string
  name:string
  area:Coordinates
  page:string
  checked:string
  availability:'unknown'
  relatedProfile?:string
  scene?:'parking-candidate'|'panorama'
  areaSource?:string
  additionalViews?:{name:string;page:string;checked:string}[]
}
export const publicViews:PublicView[] = [
  {
    id:'glory-square',name:'Glory Square',area:[37.7664,55.7067],
    page:'https://vits.tv/ru/cam/glory-square-moscow/',
    checked:'2026-12-25',availability:'unknown',scene:'parking-candidate'
  },
  {
    id:'metropolia-public-view',name:'Metropolia · street view',area:[37.69207,55.72056],
    page:'https://novostroycity.ru/novostroiki/webcams/zhk-metropolija',
    checked:'2026-12-25',availability:'unknown',relatedProfile:'metropolia',
    additionalViews:[{name:'Metropolia · second view',page:'https://cam-world.ru/cams/veb-kamera-na-2-y-ulitse-mashinostroeniya-00018296',checked:'2026-12-29'}]
  },
  {
    id:'slava-public-view',name:'Slava',area:[37.581179,55.779508],
    page:'https://youwebcams.org/moskva/zhk-slava/',
    checked:'2026-12-25',availability:'unknown',scene:'panorama',
    areaSource:'https://archi.ru/projects/russia/16319/zhk-slava-na-leningradskom-prospekte--ochered'
  },
  {
    id:'symphony34-additional-view',name:'Symphony 34',area:[37.571049,55.806206],
    page:'https://videocam.online/',
    checked:'2026-12-25',availability:'unknown',scene:'panorama',
    areaSource:'https://archi.ru/projects/russia/16450/zhk-symphony'
  },
  {
    id:'seliger-city-additional-view',name:'Seliger City',area:[37.543073,55.862319],
    page:'https://videocam.online/',
    checked:'2026-12-25',availability:'unknown',scene:'panorama',
    areaSource:'https://archi.ru/projects/russia/13824/zhk-seliger-siti'
  },
  {
    id:'icity-public-panorama',name:'iCity',area:[37.53028,55.75472],
    page:'https://kudepstasochi.ru/veb-kamera-moskva-onlajn/zhk-moskvy',
    checked:'2026-12-25',availability:'unknown',scene:'panorama',
    areaSource:'https://en.wikipedia.org/wiki/ICity'
  },
  {
    id:'set-public-view',name:'SET',area:[37.435,55.709],
    page:'https://youwebcams.org/moskva/zhk-set/',
    checked:'2026-12-29',availability:'unknown',scene:'panorama',
    areaSource:'https://www.mos.ru/upload/documents/files/5045/5_Prilojenie5.pdf#page=85'
  },
  {
    id:'jois-public-view',name:'JOIS',area:[37.507888,55.773348],
    page:'https://youwebcams.org/moskva/zhk-jois/',
    checked:'2026-12-29',availability:'unknown',scene:'panorama',
    areaSource:'https://moscow-city.guide/zhilishchnye-komlpeksy-bolshogo-siti/zhk-jois/',
    additionalViews:[{name:'JOIS · second view',page:'https://cam-world.ru/cams/3-y-silikatnyy-proezd-00018298',checked:'2026-12-29'}]
  },
  {
    id:'cityzen-public-view',name:'CityZEN',area:[37.4471,55.8334],
    page:'https://cam-world.ru/cams/veb-kamera-tushino-00021558',
    checked:'2026-12-25',availability:'unknown',scene:'panorama',
    areaSource:'https://novodoma.ru/moskva/zhk-cityzen/'
  }
]
