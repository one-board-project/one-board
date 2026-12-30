import { apiBoardService } from './api'
import type { BoardService } from './types'

export type * from './types'

export const boardService: BoardService = apiBoardService
