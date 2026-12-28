/** Only follow `?redirect=` to a page inside the app, never to another site. */
export function safeRedirect(value: unknown): string {
  return typeof value === 'string' && /^\/(?![/\\])/.test(value) ? value : '/'
}
