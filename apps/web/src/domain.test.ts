import { test } from 'node:test'
import assert from 'node:assert/strict'
import { DEMO_COVERAGE, DEMO_PARKING, fromTilePoint, observationLabel, toGeoJSON, formatObservationTime, isValidCoordinates } from './domain.ts'

test('real tile data is never treated as an availability observation', () => {
  const parking = fromTilePoint([37.61, 55.75], { subclass: 'parking', name: 'Test', status: 'free' })
  assert.equal(parking?.kind, 'facility')
  assert.equal(parking?.mode, 'real')
  assert.equal(parking?.status, 'unknown')
  assert.equal(parking?.observedAt, null)
  assert.equal(observationLabel(parking!), 'Availability unknown')
})
test('rejects other POIs and invalid positions', () => {
  assert.equal(fromTilePoint([37.61, 55.75], { subclass: 'fuel' }), null)
  assert.equal(fromTilePoint([181, 55.75], { subclass: 'parking' }), null)
  assert.equal(isValidCoordinates([NaN, 0]), false)
})
test('synthetic fixture is isolated and marked demo', () => {
  assert.equal(DEMO_PARKING.length, 8)
  assert.ok(DEMO_PARKING.every(p => p.mode === 'demo'))
  assert.equal(DEMO_COVERAGE.properties?.mode, 'demo')
  assert.equal(new Set(DEMO_PARKING.map(p => p.id)).size, DEMO_PARKING.length)
  assert.equal(toGeoJSON(DEMO_PARKING).features.length, DEMO_PARKING.length)
})
test('last-known and missing observations are labelled honestly', () => {
  assert.equal(observationLabel(DEMO_PARKING[0]), 'Was free')
  assert.equal(observationLabel(DEMO_PARKING[1]), 'Was occupied')
  assert.equal(observationLabel(DEMO_PARKING[3]), 'Availability unknown')
  assert.equal(formatObservationTime(null), 'Observation time unknown')
  assert.equal(formatObservationTime('invalid'), 'Observation time unknown')
})
