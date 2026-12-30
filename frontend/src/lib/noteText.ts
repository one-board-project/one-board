import type { BoardNote } from '@/services/boards'

/** The words of a note without their styles, for searching. */
export function noteText(note: BoardNote): string {
  return note.content
    .flatMap((block) => (block.type === 'paragraph' ? [block.content] : block.items))
    .map((line) => line.map((part) => part.text).join(''))
    .join('\n')
}

export function noteMatches(note: BoardNote, search: string): boolean {
  const words = `${note.author}\n${noteText(note)}`.toLowerCase()
  return words.includes(search.trim().toLowerCase())
}
