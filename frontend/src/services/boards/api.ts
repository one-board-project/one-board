import { ApiError, apiGet, apiPost } from '@/services/api'

import type { ActiveBoard, BoardService, PastBoard } from './types'

interface ApiBoard {
  id: number
  course_code: string
  topic: string
  people_count: number
}

interface ApiActiveBoard extends ApiBoard {
  link: string
}

interface ApiPastBoard extends ApiBoard {
  status: PastBoard['status']
  date: string
}

interface ApiHome {
  active_board: ApiActiveBoard | null
  past_boards: ApiPastBoard[]
}

function toActiveBoard(board: ApiActiveBoard): ActiveBoard {
  return {
    id: String(board.id),
    courseCode: board.course_code,
    topic: board.topic,
    peopleCount: board.people_count,
    link: board.link,
  }
}

function toPastBoard(board: ApiPastBoard): PastBoard {
  return {
    id: String(board.id),
    courseCode: board.course_code,
    topic: board.topic,
    status: board.status,
    date: board.date,
  }
}

const loadBoards = () => apiGet<ApiHome>('/boards/')

export const apiBoardService: BoardService = {
  async getHome() {
    const home = await loadBoards()
    return {
      activeBoard: home.active_board && toActiveBoard(home.active_board),
      pastBoards: home.past_boards.map(toPastBoard),
    }
  },

  /** The backend has no address for a single board, so this finds it among the user's own. */
  async getPastBoard(id) {
    const board = (await loadBoards()).past_boards.find((item) => String(item.id) === id)
    if (!board) throw new ApiError(404, 'You have no past board with this address.')
    // Notes (#7) and questions (#11) are not in the backend yet.
    return { ...toPastBoard(board), peopleCount: board.people_count, notes: [], questions: [] }
  },

  async createBoard({ courseCode, topic }) {
    return toActiveBoard(
      await apiPost<ApiActiveBoard>('/boards/', { course_code: courseCode, topic }),
    )
  },

  async joinBoard(token) {
    return toActiveBoard(await apiPost<ApiActiveBoard>('/boards/join/', { token }))
  },
}
