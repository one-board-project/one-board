/** "2026-12-19" becomes "19 Dec". */
export function formatDate(date: string) {
  return new Date(date).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  })
}

/** How long ago something happened: "5m ago", "3h ago", "2d ago", then the date after a week. */
export function formatAgo(date: string, now = new Date()) {
  const minutes = Math.max(0, Math.floor((now.getTime() - new Date(date).getTime()) / 60_000))
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return days <= 7 ? `${days}d ago` : formatDate(date)
}
