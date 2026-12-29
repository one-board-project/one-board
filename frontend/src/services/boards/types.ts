/** The study board the signed-in user is on now. */
export interface ActiveBoard {
  id: string
  courseCode: string
  topic: string
  /** Everyone who has joined, including the user (FR-04.9). */
  peopleCount: number
  link: string
}

export interface PastBoard {
  id: string
  courseCode: string
  topic: string
  /** `left` arrives with Leave board in Sprint 2. */
  status: 'ended' | 'left'
  /** The day the board ended or the user left it, as YYYY-MM-DD. */
  date: string
}

export interface HomeData {
  /** `null` when the user is not on a board. */
  activeBoard: ActiveBoard | null
  pastBoards: PastBoard[]
}

export interface NewBoard {
  courseCode: string
  topic: string
}

/**
 * Everything the homepage needs from the board API (#3). The endpoints are not
 * defined yet, so only a mock implements this for now.
 */
export interface BoardService {
  getHome(): Promise<HomeData>
  createBoard(board: NewBoard): Promise<ActiveBoard>
  joinBoard(token: string): Promise<ActiveBoard>
}
