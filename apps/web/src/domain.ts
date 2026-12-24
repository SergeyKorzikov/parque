import type { Feature, FeatureCollection, Point, Polygon } from 'geojson'

export type Mode = 'real' | 'demo'
export type ParkingStatus = 'free' | 'occupied' | 'unknown'
export type Coordinates = [number, number]
export type Parking = {
  id: string
  name: string
  coordinates: Coordinates
  source: string
  sourceUrl?: string
  counts?: {available:number; total:number; time:number}
  kind: 'facility' | 'space'
  status: ParkingStatus
  observedAt: string | null
  mode: Mode
}

export const BASEMAP = 'https://tiles.openfreemap.org/styles/dark'
export const ATTRIBUTION = 'https://www.openstreetmap.org/copyright'
export const START: Coordinates = [37.6173, 55.7582]
export const START_ZOOM = 15
export const DISCOVERY_MIN_ZOOM = 14
export const DEMO_CENTER: Coordinates = [37.6183, 55.7582]
export const DEMO_BOUNDS: [Coordinates, Coordinates] = [[37.6172, 55.7577], [37.6194, 55.7587]]
const demoTime = '2026-01-01T12:00:00Z'

// Fabricated positions and results for interface testing only; not legal spaces or CV results.
export const DEMO_PARKING: Parking[] = [
  ['D-01', 'Sample space 01', [37.61755, 55.75845], 'free'],
  ['D-02', 'Sample space 02', [37.61805, 55.75845], 'occupied'],
  ['D-03', 'Sample space 03', [37.61855, 55.75845], 'free'],
  ['D-04', 'Sample space 04', [37.61905, 55.75845], 'unknown'],
  ['D-05', 'Sample space 05', [37.61755, 55.75795], 'occupied'],
  ['D-06', 'Sample space 06', [37.61805, 55.75795], 'free'],
  ['D-07', 'Sample space 07', [37.61855, 55.75795], 'free'],
  ['D-08', 'Sample space 08', [37.61905, 55.75795], 'occupied'],
].map(([id, name, coordinates, status]) => ({
  id: id as string, name: name as string, coordinates: coordinates as Coordinates,
  status: status as ParkingStatus, mode: 'demo', kind: 'space',
  source: 'Synthetic interface scenario', observedAt: status === 'unknown' ? null : demoTime,
}))

export const DEMO_COVERAGE: Feature<Polygon> = {
  type: 'Feature',
  properties: { mode: 'demo', description: 'Illustrative footprint only; no physical observations' },
  geometry: { type: 'Polygon', coordinates: [[[37.6172,55.7577],[37.6194,55.7577],[37.6194,55.7587],[37.6172,55.7587],[37.6172,55.7577]]] },
}

export function toGeoJSON(parking: Parking[]): FeatureCollection<Point> {
  return { type: 'FeatureCollection', features: parking.map(p => ({
    type: 'Feature', id: p.id, geometry: { type: 'Point', coordinates: p.coordinates },
    properties: { id: p.id, name: p.name, status: p.status, mode: p.mode },
  })) }
}

export function observationLabel(p: Parking): string {
  if (p.status === 'unknown' || !p.observedAt || !Number.isFinite(Date.parse(p.observedAt))) return 'Availability unknown'
  return p.status === 'free' ? 'Was free' : 'Was occupied'
}

export function formatObservationTime(value: string | null): string {
  if (!value || !Number.isFinite(Date.parse(value))) return 'Observation time unknown'
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC' }).format(new Date(value)) + ' UTC'
}

export function isValidCoordinates(value: unknown): value is Coordinates {
  return Array.isArray(value) && value.length === 2 && value.every(n => typeof n === 'number' && Number.isFinite(n)) &&
    Math.abs(value[0]) <= 180 && Math.abs(value[1]) <= 90
}

export function coordinatesText(value: Coordinates): string {
  return `${Math.abs(value[1]).toFixed(4)}° ${value[1] >= 0 ? 'N' : 'S'}, ${Math.abs(value[0]).toFixed(4)}° ${value[0] >= 0 ? 'E' : 'W'}`
}

// Tiles represent OSM mapped facilities, never observations or verified individual spaces.
export function fromTilePoint(coordinates: unknown, properties: Record<string, unknown> | null): Parking | null {
  if (!isValidCoordinates(coordinates) || !properties || properties.subclass !== 'parking') return null
  const name = [properties.name_en, properties['name:en'], properties.name].find(v => typeof v === 'string' && v.trim())
  return {
    id: `osm-tile:${coordinates[0].toFixed(6)},${coordinates[1].toFixed(6)}`,
    name: typeof name === 'string' ? name : 'Mapped parking',
    coordinates, kind: 'facility', mode: 'real', source: 'OpenStreetMap via OpenFreeMap',
    sourceUrl: `https://www.openstreetmap.org/?mlat=${coordinates[1]}&mlon=${coordinates[0]}#map=19/${coordinates[1]}/${coordinates[0]}`,
    status: 'unknown', observedAt: null,
  }
}
