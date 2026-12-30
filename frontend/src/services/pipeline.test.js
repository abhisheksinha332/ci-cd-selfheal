import { test } from 'node:test'
import { strict as assert } from 'node:assert'
import { formatDuration } from './pipeline.js'

test('formats completed build duration', () => {
  assert.equal(formatDuration('2026-01-01T10:00:00Z', '2026-01-01T11:02:03Z'), '1h 2m 3s')
  assert.equal(formatDuration('2026-01-01T10:00:00Z', '2026-01-01T10:00:00Z'), '0s')
})

test('does not show a duration for unfinished or invalid builds', () => {
  assert.equal(formatDuration('2026-01-01T10:00:00Z', null), '—')
  assert.equal(formatDuration('invalid', '2026-01-01T10:00:00Z'), '—')
  assert.equal(formatDuration('2026-01-01T10:00:01Z', '2026-01-01T10:00:00Z'), '—')
})
