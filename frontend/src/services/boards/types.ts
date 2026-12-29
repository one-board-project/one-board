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

/** A piece of note text and how it is styled (FR-04.3). */
export interface NoteText {
  text: string
  style?: 'bold' | 'italic' | 'underline' | 'strike' | 'code'
}

/**
 * Notes are stored as data, not HTML, so nothing a student types can run as code.
 * The final format is decided at Sprint 2 kickoff.
 */
export type NoteBlock =
  { type: 'paragraph'; content: NoteText[] } | { type: 'bullets'; items: NoteText[][] }

/** Votes are only shown on an ended board, never changed. */
export interface Votes {
  up: number
  down: number
  /** The signed-in user's own vote. */
  mine?: 'up' | 'down'
}

/** Whoever wrote a note, question or answer. Real names are never sent (FR-01.4). */
export interface Author {
  author: string
  /** Confirmed their email. Shown once FR-01.5 is switched on. */
  authorVerified: boolean
}

export interface BoardNote extends Author {
  id: string
  /** 1 for the first person who joined, then 2, and so on. It decides the note's place. */
  joinNumber: number
  /** Whether the signed-in user wrote it. */
  mine: boolean
  updatedAt: string
  content: NoteBlock[]
  votes: Votes
}

export interface Answer extends Author {
  id: string
  createdAt: string
  text: string
  helpful: boolean
  votes: Votes
}

export interface Question extends Author {
  id: string
  createdAt: string
  text: string
  votes: Votes
  answers: Answer[]
}

/** Everything the read-only view of a past board shows. */
export interface PastBoardDetails extends PastBoard {
  peopleCount: number
  notes: BoardNote[]
  questions: Question[]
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
  /** Fails with a 404 `ApiError` when the user was never on the board (FR-02.2). */
  getPastBoard(id: string): Promise<PastBoardDetails>
  createBoard(board: NewBoard): Promise<ActiveBoard>
  joinBoard(token: string): Promise<ActiveBoard>
}
