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
}
export const publicViews:PublicView[] = [
  {
    id:'glory-square',name:'Glory Square',area:[37.7664,55.7067],
    page:'https://vits.tv/ru/cam/glory-square-moscow/',
    checked:'2026-12-25',availability:'unknown'
  },
  {
    id:'metropolia-public-view',name:'Metropolia · street view',area:[37.69207,55.72056],
    page:'https://novostroycity.ru/novostroiki/webcams/zhk-metropolija',
    checked:'2026-12-25',availability:'unknown',relatedProfile:'metropolia'
  }
]
