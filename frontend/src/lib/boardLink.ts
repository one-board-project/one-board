/**
 * Gets `p4n8wd` from `https://oneboard.example/j/p4n8wd`, with or without the https part.
 * Returns `null` when the text is not a board link.
 */
export function tokenFromLink(link: string): string | null {
  const match = link.trim().match(/^(?:https?:\/\/)?[^\s/]+\/j\/([a-z0-9]+)\/?(?:[?#].*)?$/i)
  return match?.[1] ?? null
}
