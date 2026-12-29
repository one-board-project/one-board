import { ApiError } from '@/services/api'

import { mockBoardService } from './mock'
import type { BoardService } from './types'

export type * from './types'

async function notConnected(): Promise<never> {
  throw new ApiError(503, 'Study boards are not connected yet.')
}

/** A production build never falls back to the mock. */
const unconnectedBoardService: BoardService = {
  getHome: notConnected,
  getPastBoard: notConnected,
  createBoard: notConnected,
  joinBoard: notConnected,
}

export const boardService: BoardService = import.meta.env.DEV
  ? mockBoardService
  : unconnectedBoardService
