export const NOTE_SIZE = 270

/** The six places on the Figma board, in the order people join. */
const places = [
  { x: 44, y: 121 },
  { x: 355, y: 228 },
  { x: 667, y: 108 },
  { x: -90, y: 450 },
  { x: 399, y: 548 },
  { x: 835, y: 440 },
]
const GROUP_WIDTH = 1240
const GROUP_HEIGHT = 760
const GROUPS_PER_ROW = 3

/**
 * Where a note sits on the canvas. It depends only on the order people joined, so
 * everyone sees the same layout (FR-04.5). After six notes the pattern repeats beside
 * the first group, then below it.
 */
export function notePosition(joinNumber: number) {
  const index = joinNumber - 1
  const group = Math.floor(index / places.length)
  const place = places[index % places.length]!
  return {
    x: place.x + (group % GROUPS_PER_ROW) * GROUP_WIDTH,
    y: place.y + Math.floor(group / GROUPS_PER_ROW) * GROUP_HEIGHT,
  }
}
