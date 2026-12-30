import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { apiBoardService } from '../services/boards/api'

const fetchMock = vi.fn<typeof fetch>()
const apiActive = {
  id: 7,
  course_code: 'CSC315',
  topic: 'Data link layer',
  people_count: 2,
  link: 'http://localhost:5173/j/k3v9x2m4qa',
  is_creator: true,
}
const active = {
  id: '7',
  courseCode: 'CSC315',
  topic: 'Data link layer',
  peopleCount: 2,
  link: 'http://localhost:5173/j/k3v9x2m4qa',
}
const apiPast = {
  id: 3,
  course_code: 'CSC311',
  topic: 'Process scheduling',
  people_count: 4,
  status: 'ended',
  date: '2026-12-19',
  is_creator: false,
}
const past = {
  id: '3',
  courseCode: 'CSC311',
  topic: 'Process scheduling',
  status: 'ended',
  date: '2026-12-19',
}

function reply(status: number, body: unknown) {
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }))
}

/** The method, address and body of the latest request. */
function sent() {
  const [url, init] = fetchMock.mock.lastCall ?? []
  return [init?.method, url, init?.body && JSON.parse(String(init.body))]
}

describe('board service', () => {
  beforeEach(() => {
    localStorage.clear()
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })
  afterEach(() => vi.unstubAllGlobals())

  it('loads the active and past boards', async () => {
    reply(200, { active_board: apiActive, past_boards: [apiPast] })
    expect(await apiBoardService.getHome()).toEqual({ activeBoard: active, pastBoards: [past] })
    expect(sent()).toEqual(['GET', '/api/boards/', undefined])

    reply(200, { active_board: null, past_boards: [] })
    expect(await apiBoardService.getHome()).toEqual({ activeBoard: null, pastBoards: [] })
  })

  it('opens a past board, without notes or questions for now', async () => {
    reply(200, { active_board: null, past_boards: [apiPast] })
    expect(await apiBoardService.getPastBoard('3')).toEqual({
      ...past,
      peopleCount: 4,
      notes: [],
      questions: [],
    })
  })

  it('does not find a past board that is active or was never joined', async () => {
    for (const id of ['7', '99', 'unknown']) {
      reply(200, { active_board: apiActive, past_boards: [apiPast] })
      await expect(apiBoardService.getPastBoard(id)).rejects.toMatchObject({ status: 404 })
    }
  })

  it('creates a board', async () => {
    reply(201, apiActive)
    const board = { courseCode: 'CSC315', topic: 'Data link layer' }
    expect(await apiBoardService.createBoard(board)).toEqual(active)
    expect(sent()).toEqual([
      'POST',
      '/api/boards/',
      { course_code: 'CSC315', topic: 'Data link layer' },
    ])
  })

  it('joins a board, and passes on why it could not', async () => {
    reply(200, apiActive)
    expect(await apiBoardService.joinBoard('k3v9x2m4qa')).toEqual(active)
    expect(sent()).toEqual(['POST', '/api/boards/join/', { token: 'k3v9x2m4qa' }])

    reply(410, { detail: 'That session has ended, so the link no longer works.' })
    await expect(apiBoardService.joinBoard('k3v9x2m4qa')).rejects.toMatchObject({
      status: 410,
      message: 'That session has ended, so the link no longer works.',
    })
  })
})
