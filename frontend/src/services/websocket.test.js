import { strict as assert } from 'node:assert'
import { test } from 'node:test'
import { websocketUrl } from './websocket.js'

test('uses the configured backend for secure websocket connections', () => {
  assert.equal(websocketUrl('https://backend.azurewebsites.net', {
    protocol: 'https:',
    hostname: 'frontend.azurewebsites.net',
  }), 'wss://backend.azurewebsites.net/api/v1/ws/events')
})

test('preserves the local backend fallback', () => {
  assert.equal(websocketUrl('', {
    protocol: 'http:',
    hostname: 'localhost',
  }), 'ws://localhost:8000/api/v1/ws/events')
})

test('supports a relative API base URL', () => {
  assert.equal(websocketUrl('/proxy', {
    href: 'https://frontend.example/',
  }), 'wss://frontend.example/proxy/api/v1/ws/events')
})
