import { ApiError } from '@/services/api'

import { processScheduling } from './mockPastBoard'
import type { ActiveBoard, BoardService, PastBoard } from './types'

/** Stand-in for the board API in the screen tests. It lives in memory. */
const pastBoards: PastBoard[] = [
  {
    id: 'b1',
    courseCode: 'CSC311',
    topic: 'Process scheduling',
    status: 'ended',
    date: '2026-12-19',
  },
  {
    id: 'b2',
    courseCode: 'MTH211',
    topic: 'Linear transformations',
    status: 'left',
    date: '2026-12-17',
  },
  { id: 'b3', courseCode: 'CSC315', topic: 'Physical layer', status: 'ended', date: '2026-12-14' },
  { id: 'b4', courseCode: 'STA211', topic: 'Bayes’ theorem', status: 'ended', date: '2026-12-10' },
]

/** oneboard.example/j/p4n8wd can be joined. oneboard.example/j/h2c9rt has ended. */
const sharedBoard: ActiveBoard = {
  id: 'b5',
  courseCode: 'CSC315',
  topic: 'Data link layer',
  peopleCount: 7,
  link: 'oneboard.example/j/p4n8wd',
}
const ENDED_TOKEN = 'h2c9rt'

let activeBoard: ActiveBoard | null = null

/** Lets each test start without an active board. */
export function resetMockBoards() {
  activeBoard = null
}

function requireNoActiveBoard() {
  if (activeBoard) throw new ApiError(409, 'You are already on an active board.')
}

export const mockBoardService: BoardService = {
  async getHome() {
    return { activeBoard, pastBoards }
  },

  async getPastBoard(id) {
    const board = pastBoards.find((item) => item.id === id)
    if (!board) throw new ApiError(404, 'You have no past board with this address.')
    // Only Process scheduling (b1) has content. The others show the empty state.
    if (id === 'b1') return { ...board, ...processScheduling }
    return { ...board, peopleCount: 1, notes: [], questions: [] }
  },

  async createBoard({ courseCode, topic }) {
    requireNoActiveBoard()
    const token = Math.random().toString(36).slice(2, 8).padEnd(6, '0')
    activeBoard = {
      id: `mock-${token}`,
      courseCode,
      topic,
      peopleCount: 1,
      link: `oneboard.example/j/${token}`,
    }
    return activeBoard
  },

  async joinBoard(token) {
    requireNoActiveBoard()
    if (token === ENDED_TOKEN) {
      throw new ApiError(410, 'That session has ended, so the link no longer works.')
    }
    if (!sharedBoard.link.endsWith(`/${token}`)) {
      throw new ApiError(404, 'We couldn’t find that board. Check the link and try again.')
    }
    activeBoard = sharedBoard
    return activeBoard
  },
}
