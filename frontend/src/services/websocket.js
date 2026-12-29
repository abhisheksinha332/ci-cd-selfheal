export function websocketUrl(baseUrl, location) {
  const url = new URL(baseUrl || `${location.protocol}//${location.hostname}:8000`, location.href)
  url.pathname = `${url.pathname.replace(/\/+$/, '')}/api/v1/ws/events`
  url.search = ''
  url.hash = ''
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  return url.href
}
