export function formatDuration(start, finish) {
  if (!start || !finish) return '—'
  const seconds = Math.floor((Date.parse(finish) - Date.parse(start)) / 1000)
  if (!Number.isFinite(seconds) || seconds < 0) return '—'
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainder = seconds % 60
  return [hours && `${hours}h`, (hours || minutes) && `${minutes}m`, `${remainder}s`].filter(Boolean).join(' ')
}
